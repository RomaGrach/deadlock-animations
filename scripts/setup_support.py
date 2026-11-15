"""Deterministic downloads and SDK configuration, without starting an engine."""
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import shutil
import stat
import tempfile
import urllib.parse
import urllib.request
import zipfile


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    stage = path.with_suffix(path.suffix + '.tmp')
    stage.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    stage.replace(path)


def download(url, destination, sha256):
    """Only HTTPS, streamed to .part, verified before publishing the cache entry."""
    if urllib.parse.urlsplit(url).scheme != 'https' or not re.fullmatch('[0-9a-f]{64}', sha256):
        raise ValueError('An HTTPS URL and pinned SHA-256 are required')
    destination = Path(destination)
    if destination.exists():
        if digest(destination) != sha256:
            raise ValueError(f'Cached digest mismatch: {destination}; file preserved')
        return destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(destination.suffix + '.part')
    request = urllib.request.Request(url, headers={'User-Agent':'Deadlock-Animations-Setup/0.2'})
    with urllib.request.urlopen(request, timeout=120) as response, partial.open('wb') as output:
        if urllib.parse.urlsplit(response.url).scheme != 'https':
            raise ValueError('Download redirected outside HTTPS')
        shutil.copyfileobj(response, output, 1024 * 1024)
    if digest(partial) != sha256:
        raise ValueError(f'Download digest mismatch: {partial}; file preserved')
    partial.replace(destination)
    return destination


def checked_members(names):
    for name in names:
        windows = PureWindowsPath(name)
        if windows.is_absolute() or windows.drive or '..' in windows.parts or '\x00' in name:
            raise ValueError('Archive path escapes destination: ' + name)


def extract_zip(archive, destination):
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError(destination)
    with zipfile.ZipFile(archive) as source:
        checked_members(source.namelist())
        for item in source.infolist():
            if stat.S_ISLNK(item.external_attr >> 16):
                raise ValueError('Archive symlinks are not supported')
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='unpack-', dir=destination.parent) as temporary:
            stage = Path(temporary) / 'payload'
            source.extractall(stage)
            stage.rename(destination)


def steam_game(explicit=None, roots=()):
    if explicit:
        path = Path(explicit)
        if path.is_file() and path.name.lower() == 'deadlock.exe':
            return path.resolve()
        for suffix in ('game/bin/win64/deadlock.exe', 'bin/win64/deadlock.exe'):
            if (path / suffix).is_file():
                return (path / suffix).resolve()
        raise FileNotFoundError('Deadlock executable not found at --game')
    candidates = [Path(p) for p in roots]
    if os.name == 'nt' and not roots:
        import winreg
        for hive, key, field in [(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam','SteamPath'),
                                 (winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\WOW6432Node\Valve\Steam','InstallPath')]:
            try:
                with winreg.OpenKey(hive,key) as handle:
                    candidates.append(Path(winreg.QueryValueEx(handle,field)[0]))
            except OSError:
                pass
    libraries = set(candidates)
    for candidate in candidates:
        vdf = candidate / 'steamapps/libraryfolders.vdf'
        if vdf.is_file():
            libraries.update(Path(x.replace('\\\\','\\')) for x in re.findall(r'"path"\s+"([^"\n]+)"',vdf.read_text(encoding='utf-8')))
    for library in sorted(libraries, key=str):
        path = library / 'steamapps/common/Deadlock/game/bin/win64/deadlock.exe'
        if path.is_file():
            return path.resolve()
    raise FileNotFoundError('Install Deadlock in Steam (app 1422450), then rerun the same setup command, or pass --game <Deadlock folder>.')


def register_bridge(text):
    """Insert one KV3 tool record without replacing other tools."""
    if re.search(r'm_Name\s*=\s*"s2fm_mcp"',text):
        if not re.search(r'm_Library\s*=\s*"tools/s2fm_mcp\.dll"',text):
            raise ValueError('Existing s2fm_mcp registration differs; preserve it')
        return text
    match = re.search(r'm_EngineTools\s*=\s*\[',text)
    if not match:
        raise ValueError('SDK has no supported m_EngineTools KV3 array')
    entry = '\n { m_Name = "s2fm_mcp" m_FriendlyName = "S2FM MCP background bridge" m_Library = "tools/s2fm_mcp.dll" m_AssetTypes = [] },\n'
    return text[:match.end()] + entry + text[match.end():]


def backup_replace(path, data, backups):
    path, backups = Path(path), Path(backups)
    if path.exists() and path.read_bytes() == data:
        return False
    backups.mkdir(parents=True, exist_ok=True)
    if path.exists():
        backup = backups / (path.name + '.' + digest(path) + '.bak')
        if not backup.exists():
            shutil.copy2(path,backup)
    path.parent.mkdir(parents=True,exist_ok=True)
    stage = path.with_suffix(path.suffix + '.setup-tmp')
    stage.write_bytes(data)
    stage.replace(path)
    return True


def populate_sdk(game_exe, sdk, receipt_path):
    """Read Steam resources, write a separate SDK, resume via per-file identities."""
    source = Path(game_exe).resolve().parents[2] / 'citadel'
    sdk = Path(sdk).resolve()
    steam_root = Path(game_exe).resolve().parents[3]
    if sdk == steam_root or sdk.is_relative_to(steam_root) or steam_root.is_relative_to(sdk):
        raise ValueError('SDK must be outside the Steam game installation')
    destination = sdk / 'game/citadel'
    receipt_path = Path(receipt_path)
    old = json.loads(receipt_path.read_text()) if receipt_path.is_file() else {}
    records = old.get('files',{})
    sources = [p for p in source.glob('*.vpk') if 'shader' not in p.name.lower()]
    for name in ('cfg','maps','panorama','resource'):
        folder = source / name
        if folder.is_dir():
            sources.extend(p for p in folder.rglob('*') if p.is_file())
    if not any(p.name == 'pak01_dir.vpk' for p in sources):
        raise FileNotFoundError('Installed game has no pak01_dir.vpk')
    copy_bytes = sum(p.stat().st_size for p in sources if not (destination/p.relative_to(source)).exists())
    if shutil.disk_usage(sdk).free < copy_bytes + 2 * 1024**3:
        raise OSError('Insufficient disk space to copy game resources into SDK')
    for item in sources:
        if item.is_symlink():
            raise ValueError('Unexpected linked game resource: ' + str(item))
        relative = item.relative_to(source).as_posix()
        target = destination / relative
        identity = {'bytes':item.stat().st_size,'mtime_ns':item.stat().st_mtime_ns}
        previous = records.get(relative)
        if previous == identity and target.is_file() and target.stat().st_size == identity['bytes']:
            continue
        if target.exists() and previous is None:
            if digest(target) == digest(item):
                records[relative] = identity
                continue
            # This is an explicit SDK preparation; preserve old assets before replacing.
            backup = sdk / '_deadlock_setup_backups/game-citadel' / relative
            backup.parent.mkdir(parents=True,exist_ok=True)
            if not backup.exists():
                target.rename(backup)
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(item,target)
        records[relative] = identity
        write_json(receipt_path,{'files':records,'source':str(source)})
    disabled = destination / 'readonly_tools_asset_info.binOFF'
    enabled = destination / 'readonly_tools_asset_info.bin'
    if disabled.is_file() and not enabled.exists():
        shutil.copy2(disabled,enabled)
    if not enabled.exists():
        raise FileNotFoundError('CSDK is missing readonly_tools_asset_info.bin[OFF]')
    for prefix in ('game','content'):
        (sdk / prefix / 'citadel_addons/deadlock_sfm_check').mkdir(parents=True,exist_ok=True)
    return len(sources)
