"""Install the portable Deadlock toolchain. No engine or model is started."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from materialize_runtime import materialize, render_tree
from setup_support import backup_replace, digest, download, extract_zip, populate_sdk, register_bridge, steam_game, write_json

PACKAGE = Path(__file__).resolve().parents[1]
VERSION = '0.3.0'


def run(argv, *, cwd=None, capture=False, timeout=3600):
    print('RUN', ' '.join(map(str,argv)), flush=True)
    result = subprocess.run(list(map(str,argv)), cwd=cwd, check=True, timeout=timeout,
                            capture_output=capture, text=True,
                            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    return result.stdout.strip() if capture else None


class Bootstrap:
    def __init__(self,args):
        self.args = args
        self.root = Path(args.root).resolve()
        self.root.mkdir(parents=True,exist_ok=True)
        self.cache = self.root / 'cache'
        self.cache.mkdir(exist_ok=True)
        self.lock = json.loads((PACKAGE/'config/downloads.lock.json').read_text())
        self.uv = Path(args.uv).resolve()
        self.runtime = self.root / ('runtime-' + VERSION)
        self.project = self.root / 'projects'
        self.report_path = self.root / 'setup-report.json'
        self.report = {'version':VERSION,'engine_started':False,'model_loaded':False,'stages':{},'complete':False}
        self.environment = self.root / 'setup-env/Scripts/python.exe'

    def stage(self,name,action):
        print('STAGE',name,flush=True)
        try:
            value = action()
            self.report['stages'][name] = {'ok':True,'result':value}
            write_json(self.report_path,self.report)
            return value
        except Exception as error:
            self.report['stages'][name] = {'ok':False,'error':str(error)}
            write_json(self.report_path,self.report)
            raise

    def python(self,version):
        run([self.uv,'python','install',version,'--no-bin','--no-registry'])
        return Path(run([self.uv,'python','find','--managed-python',version],capture=True).splitlines()[-1])

    def venv(self,path,python):
        path = Path(path)
        executable = path / 'Scripts/python.exe'
        if not executable.exists():
            run([self.uv,'venv','--python',python,path])
        return executable

    def pip(self,python,*packages,target=None):
        command = [self.uv,'pip','install','--python',python]
        if target:
            command += ['--target',target]
        run(command + list(packages))

    def asset(self,name):
        item = self.lock['assets'][name]
        return download(item['url'],self.cache/item['file'],item['sha256'])

    def archive(self,name,destination,marker):
        destination = Path(destination)
        receipt = destination / '.deadlock-archive.json'
        expected = self.lock['assets'][name]['sha256']
        if receipt.is_file():
            record = json.loads(receipt.read_text())
            if record['sha256'] != expected or not (destination/marker).exists():
                raise ValueError(f'Installed archive changed: {destination}')
            return destination
        if destination.exists():
            raise FileExistsError(f'Unowned directory preserved: {destination}')
        extract_zip(self.asset(name),destination)
        if not (destination/marker).exists():
            raise FileNotFoundError(f'Archive layout changed: {name}, expected {marker}')
        write_json(receipt,{'sha256':expected,'source':self.lock['assets'][name]['url']})
        return destination

    def tooling(self):
        self.environment = self.venv(self.root/'setup-env',sys.executable)
        self.pip(self.environment,'py7zr==1.0.0','gdown==5.2.0')
        return {'python':sys.executable,'helper_environment':str(self.environment)}

    def sdk(self):
        sdk = Path(self.args.sdk).resolve() if self.args.sdk else self.root/'sdk/Reduced_CSDK_13'
        if (sdk/'game/bin/win64/deadlock.exe').is_file():
            return sdk
        if self.args.sdk:
            raise FileNotFoundError('Provided --sdk is not an installed CSDK 13')
        archive = Path(self.args.sdk_archive).resolve() if self.args.sdk_archive else self.cache/'Reduced_CSDK_13.7z'
        if not archive.is_file():
            # Published by the community CSDK maintainers at the documented page.
            # They provide no independent digest; record the first downloaded digest.
            run([self.environment,'-m','gdown','--id',self.lock['csdk13']['drive_file_id'],
                 '--continue','--output',str(archive)+'.part'],timeout=14400)
            Path(str(archive)+'.part').replace(archive)
        hash_path = self.cache/'csdk13-download.json'
        actual = digest(archive)
        if hash_path.exists() and json.loads(hash_path.read_text())['sha256'] != actual:
            raise ValueError('CSDK archive changed since this setup first downloaded it; file preserved')
        write_json(hash_path,{'sha256':actual,'source':self.lock['csdk13']['source_page'],
                              'verification':'first-download digest; upstream publishes no independent SHA256'})
        destination = self.root/'sdk'
        if destination.exists():
            raise FileExistsError('Incomplete SDK preserved; inspect it before retrying')
        destination.parent.mkdir(parents=True,exist_ok=True)
        # py7zr is installed only in the dedicated setup environment.
        code = """import py7zr,sys;from pathlib import PureWindowsPath
with py7zr.SevenZipFile(sys.argv[1]) as z:
 for name in z.getnames():
  p=PureWindowsPath(name)
  if p.drive or p.is_absolute() or '..' in p.parts:raise ValueError('Unsafe archive member')
 z.extractall(sys.argv[2])
"""
        with tempfile.TemporaryDirectory(prefix='sdk-unpack-',dir=self.root) as stage:
            run([self.environment,'-c',code,archive,stage],timeout=14400)
            candidate = Path(stage)/'Reduced_CSDK_13'
            if not (candidate/'game/bin/win64/deadlock.exe').is_file():
                raise ValueError('CSDK archive layout changed')
            destination.mkdir()
            candidate.rename(sdk)
        return sdk

    def prepare_config(self,game,sdk):
        py38 = self.python('3.8.20') if self.args.features != 'replay' else self.root/'unused-python38/python.exe'
        ffmpeg = self.archive('ffmpeg',self.root/'tools/ffmpeg',self.lock['assets']['ffmpeg']['marker'])
        ffmpeg = next(ffmpeg.rglob('ffmpeg.exe'))
        config = {'runtime_root':str(self.runtime),'project_root':str(self.project),'sdk_root':str(sdk),
                  'python312_home':str(Path(sys.executable).parent),'python38_home':str(py38.parent),
                  'game':str(game),'ffmpeg':str(ffmpeg),'ffprobe':str(ffmpeg.with_name('ffprobe.exe')),
                  'resource_desk':str(Path(self.args.resource_desk).resolve()) if self.args.resource_desk else str(self.runtime/'resource-desk')}
        config.update(source=str(self.root/'tools/dolly-source/deadlock-dolly-0.7.22-beta'),
                      bundle=str(self.root/'tools/dolly-portable/DeadlockDolly'),
                      virtual_desktop=str(self.root/'tools/VirtualDesktop.exe'),
                      python_deps=str(self.root/'replay-env/Lib/site-packages'),
                      dolly_tag='v0.7.22-beta',source_tag='v0.7.22-beta',bundle_tag='v0.7.22-beta')
        render_tree(config)  # validate all paths before installing runtime
        if not self.runtime.exists():
            outputs = render_tree(config)
            with tempfile.TemporaryDirectory(prefix='runtime-stage-',dir=self.root) as temporary:
                stage = Path(temporary)/'runtime'
                stage.mkdir()
                for name,text in outputs.items():
                    target = stage/name
                    target.parent.mkdir(parents=True,exist_ok=True)
                    target.write_text(text,encoding='utf-8',newline='\n')
                write_json(stage/'materialization.json',{'source_package':'deadlock-animations '+VERSION,
                    'files':{name:hashlib.sha256(text.encode()).hexdigest() for name,text in outputs.items()}})
                stage.rename(self.runtime)
        else:
            expected = render_tree(config)
            for name,text in expected.items():
                path = self.runtime/name
                if not path.is_file() or path.read_text(encoding='utf-8') != text:
                    raise ValueError('Existing runtime source differs; use a new --root: ' + name)
        self.project.mkdir(parents=True,exist_ok=True)
        (self.project/'MCP_Copies').mkdir(exist_ok=True)
        write_json(self.root/'machine.local.json',config)
        return config

    def s2fm(self,config):
        sdk = Path(config['sdk_root'])
        game = Path(config['game'])
        # Reject Steam overlap BEFORE any bridge registration/asset replacement.
        populate_sdk(game,sdk,self.root/'sdk-resources.json')
        bridge = self.runtime/'s2fm-file-mcp'
        python = self.venv(bridge/'.venv',sys.executable)
        self.pip(python,'mcp==2.3.0')
        # Resolve wheels against Python 3.8, not the setup interpreter.
        py38 = Path(config['python38_home'])/'python.exe'
        self.pip(py38,'PySide2==5.15.2.1','shiboken2==5.15.2.1',target=bridge/'runtime38')
        self.archive('vrf',bridge/'tools/vrf20','Source2Viewer-CLI.exe')
        compiler = self.archive('tcc',self.root/'tools/tcc','tcc/tcc.exe')/'tcc/tcc.exe'
        dll = bridge/'native/s2fm_mcp.dll'
        run([compiler,'-shared','-o',dll,bridge/'native/bridge.c','-luser32'])
        backups = sdk/'_deadlock_setup_backups'
        backup_replace(sdk/'game/bin/win64/tools/s2fm_mcp.dll',dll.read_bytes(),backups)
        for name in ('enginetools.txt','sdkenginetools.txt'):
            path = sdk/'game/bin'/name
            updated = register_bridge(path.read_text(encoding='utf-8-sig'))
            backup_replace(path,updated.encode('utf-8'),backups)
        backup_replace(sdk/'_guard_tools/csdk_net_probe.exe',Path(sys.executable).read_bytes(),backups)
        backup_replace(sdk/'_guard_tools/python312.dll',(Path(sys.executable).parent/'python312.dll').read_bytes(),backups)
        self.network_policy(config)
        if self.args.defer_network_policy:
            return {'prepared':True,'verification_deferred':'SDK executables are not run until the scoped network policy is installed'}
        # This is only user-authored scene metadata, no Valve model/texture payload.
        template = self.project/'Deadlock_Empty_Template.dmx'
        if not template.exists():
            run([sdk/'game/bin/win64/dmxconvert.exe','-i',PACKAGE/'assets/empty_scene.dmx.in',
                 '-o',template,'-oe','binary'])
        roundtrip = self.root/'template-roundtrip.txt'
        run([sdk/'game/bin/win64/dmxconvert.exe','-i',template,'-o',roundtrip,'-oe','keyvalues2'])
        if 'DmeFilmClip' not in roundtrip.read_text(encoding='utf-8-sig'):
            raise ValueError('Template DMX round-trip failed')
        # Import the full schema catalogue, never start the editor.
        run([python,'-X','utf8',bridge/'call.py','--output',self.root/'mcp-catalog.json','--timeout','60'],timeout=90)
        catalogue = json.loads((self.root/'mcp-catalog.json').read_text())
        if not catalogue.get('tools'):
            raise ValueError('MCP returned no tools; inspect mcp-catalog.json')
        return {'template':str(template),'catalogue':str(self.root/'mcp-catalog.json'),'engine_started':False}

    def network_policy(self,config):
        script = self.runtime/'guard/wfp_offline.py'
        if self.args.defer_network_policy:
            self.report['network_policy']='deferred; rendering is not ready until configured'
            return
        # Elevate only the scoped WFP helper, never the editor, Python main setup or Steam.
        ps = PACKAGE/'scripts/configure_network.ps1'
        run(['powershell.exe','-NoProfile','-File',ps,'-Python',sys.executable,
             '-PolicyScript',script,'-Sdk',config['sdk_root']],timeout=300)
        result = json.loads((script.parent/'wfp_rules.json').read_text())
        if not result.get('success'):
            raise RuntimeError('SDK offline policy was not installed; see guard/wfp_rules.json')
        probe = self.root/'network-probe.json'
        environment = dict(os.environ,PYTHONHOME=config['python312_home'])
        subprocess.run([str(Path(config['sdk_root'])/'_guard_tools/csdk_net_probe.exe'),
            str(self.runtime/'guard/tools/probe_network.py'),str(probe)],env=environment,
            check=True,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW)
        observed = json.loads(probe.read_text())
        if any(observed[host].get('winerror') != 10013 for host in ('1.1.1.1','8.8.8.8')):
            raise RuntimeError('SDK offline policy did not pass the real probe; see network-probe.json')
        self.report['network_policy']='installed for SDK executables only; actual probe passed'

    def replay(self,config):
        self.archive('dolly_source',self.root/'tools/dolly-source','deadlock-dolly-0.7.22-beta/dolly')
        portable = self.archive('dolly_portable',self.root/'tools/dolly-portable','DeadlockDolly/_internal')
        python = self.venv(self.root/'replay-env',sys.executable)
        self.pip(python,'numpy==2.2.6','scipy==1.15.3','Pillow==11.3.0','soundfile==0.13.1')
        build = sys.getwindowsversion().build
        asset = 'virtual_24h2' if build >= 26100 else ('virtual_11' if build >= 22000 else 'virtual_10')
        target = Path(config['virtual_desktop'])
        target.parent.mkdir(parents=True,exist_ok=True)
        payload = self.asset(asset)
        if target.exists() and digest(target) != digest(payload):
            raise FileExistsError('Existing VirtualDesktop helper differs; preserved')
        if not target.exists():
            shutil.copy2(payload,target)
        listing = subprocess.run([str(target),'/List','/GetCurrentDesktop'],capture_output=True,text=True,timeout=30,
            creationflags=subprocess.CREATE_NO_WINDOW)
        result = listing.stdout
        if 'Current desktop:' not in result or 'Count of desktops:' not in result:
            raise RuntimeError('VirtualDesktop helper is incompatible with this Windows build: '+listing.stderr)
        # Only inspect desktops. No creation/switching or game process during install.
        return {'helper_listing':result,'python':str(python),'game_compatibility':'requires a local demo preflight; no capture started'}

    def momask(self,config):
        model = self.runtime/'motion-generation/momask-local'
        python = self.venv(model/'.venv',self.python('3.10.16'))
        self.pip(python,'torch==2.2.2','torchvision==0.17.2','--index-url','https://download.pytorch.org/whl/cu121')
        self.pip(python,'numpy==1.23.5','scipy==1.10.1','einops==0.6.1','matplotlib==3.8.4',
                 'ftfy==6.3.1','regex==2024.11.6','tqdm==4.67.1','Pillow==11.3.0')
        source = self.archive('momask',model/'source',self.lock['assets']['momask']['marker'])
        actual = next(p for p in source.iterdir() if p.is_dir())
        repo = model/'repo'
        if not repo.exists():
            shutil.copytree(actual,repo)
        clip_source = self.asset('clip_source')
        self.pip(python,clip_source)
        weights = self.cache/'humanml3d_models.zip'
        if not weights.exists():
            run([self.environment,'-m','gdown','--id','1vXS7SHJBgWPt59wupQ5UUzhFObrnGkQ0','--continue','-O',str(weights)+'.part'],timeout=14400)
            Path(str(weights)+'.part').replace(weights)
        if digest(weights) != self.lock['momask_weights_sha256']:
            raise ValueError('MoMask weights checksum mismatch')
        unpacked = model/'weights-unpacked'
        if not unpacked.exists():
            extract_zip(weights,unpacked)
        checkpoint = next((p for p in unpacked.rglob('t2m') if p.is_dir()),None)
        if checkpoint is None and (unpacked/'rvq_nq6_dc512_nc512_noshare_qdp0.2').is_dir():
            checkpoint = unpacked
        if checkpoint is None:
            raise ValueError('MoMask checkpoint archive layout changed')
        shutil.copytree(checkpoint,repo/'checkpoints/t2m',dirs_exist_ok=True)
        clip_weights = self.asset('clip_weights')
        (model/'weights/clip').mkdir(parents=True,exist_ok=True)
        shutil.copy2(clip_weights,model/'weights/clip/ViT-B-32.pt')
        for folder in ('cache/tmp','cache/matplotlib','outputs'):
            (model/folder).mkdir(parents=True,exist_ok=True)
        checked = json.loads(run([python,model/'generate.py','--check'],capture=True))
        if not checked.get('ready'):
            raise ValueError('MoMask files are incomplete: '+str(checked.get('missing')))
        write_json(model/'installation_manifest.json',{'status':'files_checked_not_generated','momask_commit':self.lock['momask_commit'],
            'weights_sha256':digest(weights),'python':str(python),'gpu_started':False})
        return {'files_checked':True,'gpu_started':False,'generation_tested':False}

    def agents(self,config):
        from install_skills import install
        targets = ('codex','claude') if self.args.agent == 'both' else (() if self.args.agent == 'none' else (self.args.agent,))
        for agent in targets:
            base = Path.home()/('.agents' if agent == 'codex' else '.claude')/'skills'
            for name in ('s2fm-deadlock','deadlock-reels'):
                destination = base/name
                if destination.exists():
                    # Preserve an existing unrelated skill; accept only our prior installation.
                    marker = destination/'references/installation.local.json'
                    if not marker.is_file() or json.loads(marker.read_text())['root'] != str(self.root):
                        raise FileExistsError(f'Existing skill preserved: {destination}; use -Agent none or install into a separate project')
            if not any((base/name).exists() for name in ('s2fm-deadlock','deadlock-reels')):
                install(agent,'user')
            for name in ('s2fm-deadlock','deadlock-reels'):
                write_json(base/name/'references/installation.local.json',{'root':str(self.root),'config':str(self.root/'machine.local.json'),
                    'repository':str(PACKAGE),'bridge_python':str(self.runtime/'s2fm-file-mcp/.venv/Scripts/python.exe')})
        write_json(self.root/'claude-mcp.example.json',{'mcpServers':{'s2fm-scene-files':{'command':str(self.runtime/'s2fm-file-mcp/.venv/Scripts/python.exe'),
            'args':['-X','utf8',str(self.runtime/'s2fm-file-mcp/server.py')],'cwd':str(self.runtime/'s2fm-file-mcp')}}})
        return {'agents':list(targets),'eager_mcp_enabled':False}

    def execute(self):
        self.stage('tooling',self.tooling)
        if self.args.features == 'tooling':
            self.report['complete']=True
            write_json(self.report_path,self.report)
            return
        game = self.stage('find_deadlock',lambda:str(steam_game(self.args.game)))
        sdk = self.stage('sdk',lambda:str(self.sdk())) if self.args.features in ('all','s2fm','momask') else self.root/'sdk/Reduced_CSDK_13'
        config = self.stage('configuration',lambda:self.prepare_config(game,sdk))
        if self.args.features in ('all','s2fm','momask'):
            self.stage('s2fm',lambda:self.s2fm(config))
        if self.args.features in ('all','replay'):
            self.stage('replay',lambda:self.replay(config))
        if self.args.features in ('all','momask'):
            self.stage('momask',lambda:self.momask(config))
        self.stage('agents',lambda:self.agents(config))
        from doctor import inspect
        modes = ['s2fm','replay','momask'] if self.args.features == 'all' else (['s2fm','momask'] if self.args.features == 'momask' else [self.args.features])
        checks = {mode:inspect(config,mode) for mode in modes}
        self.report['doctor']=checks
        self.report['complete']=all(value['ok'] for value in checks.values()) and not self.args.defer_network_policy
        self.report['visual_render_tested']=False
        self.report['config']=str(self.root/'machine.local.json')
        write_json(self.report_path,self.report)
        if not self.report['complete']:
            raise RuntimeError('Setup prepared but readiness checks are incomplete; inspect setup-report.json and rerun the same command')
        print('SETUP COMPLETE. No engine/model was started. Config:',self.root/'machine.local.json')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',required=True)
    parser.add_argument('--uv',required=True)
    parser.add_argument('--features',choices=['all','s2fm','replay','momask','tooling'],default='all')
    parser.add_argument('--agent',choices=['both','codex','claude','none'],default='both')
    parser.add_argument('--game')
    parser.add_argument('--sdk')
    parser.add_argument('--sdk-archive')
    parser.add_argument('--resource-desk')
    parser.add_argument('--defer-network-policy',action='store_true')
    args = parser.parse_args()
    if os.name != 'nt':
        parser.exit(1,'Windows x64 required.\n')
    try:
        Bootstrap(args).execute()
    except Exception as error:
        parser.exit(1,str(error)+'\nSetup state/cache are retained; rerun the same command after resolving this reported error.\n')


if __name__ == '__main__':
    main()
