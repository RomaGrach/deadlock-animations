import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from setup_support import backup_replace, checked_members, download, extract_zip, populate_sdk, register_bridge, steam_game


class SetupTests(unittest.TestCase):
    def test_cached_download_must_match_pin(self):
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder)/'archive.zip';target.write_bytes(b'good')
            with patch('urllib.request.urlopen',side_effect=AssertionError('no network for verified cache')):
                self.assertEqual(download('https://example.com/file',target,hashlib.sha256(b'good').hexdigest()),target)
            with self.assertRaises(ValueError):
                download('https://example.com/file',target,'0'*64)
            self.assertEqual(target.read_bytes(),b'good')

    def test_download_rejects_tampered_stream(self):
        class Response(io.BytesIO):
            url='https://example.com/file'
        with tempfile.TemporaryDirectory() as folder,patch('urllib.request.urlopen',return_value=Response(b'bad')):
            target=Path(folder)/'file.zip'
            with self.assertRaises(ValueError):
                download('https://example.com/file',target,'0'*64)
            self.assertFalse(target.exists())
            self.assertTrue(Path(str(target)+'.part').exists())

    def test_zip_slip_rejected_before_writing(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);archive=root/'bad.zip'
            with zipfile.ZipFile(archive,'w') as z:z.writestr('../outside.txt','bad')
            with self.assertRaises(ValueError):extract_zip(archive,root/'unpack')
            self.assertFalse((root/'outside.txt').exists())
            self.assertFalse((root/'unpack').exists())
        for member in ['C:/bad.txt','C:bad.txt','\\\\host/share/bad','a/../../bad']:
            with self.assertRaises(ValueError):checked_members([member])

    def test_archive_is_installed_atomically_and_not_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);archive=root/'ok.zip'
            with zipfile.ZipFile(archive,'w') as z:z.writestr('bin/tool.txt','ok')
            extract_zip(archive,root/'install')
            self.assertEqual((root/'install/bin/tool.txt').read_text(),'ok')
            with self.assertRaises(FileExistsError):extract_zip(archive,root/'install')

    def test_tool_registration_is_idempotent_and_keeps_other_tools(self):
        source='{ m_EngineTools = [ { m_Name = "hammer" }, ] }'
        result=register_bridge(source)
        self.assertIn('m_Name = "hammer"',result)
        self.assertEqual(result,register_bridge(result))
        self.assertEqual(result.count('m_Name = "s2fm_mcp"'),1)
        with self.assertRaises(ValueError):register_bridge('{ unknown = [] }')

    def test_backup_survives_repeated_configuration(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);path=root/'tools.txt';path.write_bytes(b'original')
            self.assertTrue(backup_replace(path,b'configured',root/'backup'))
            self.assertFalse(backup_replace(path,b'configured',root/'backup'))
            backups=list((root/'backup').glob('*.bak'))
            self.assertEqual(len(backups),1)
            self.assertEqual(backups[0].read_bytes(),b'original')

    def test_find_steam_library_without_hardcoded_drive(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);steam=root/'Steam';library=root/'Library'
            (steam/'steamapps').mkdir(parents=True)
            (steam/'steamapps/libraryfolders.vdf').write_text('"path" "'+str(library).replace('\\','\\\\')+'"')
            game=library/'steamapps/common/Deadlock/game/bin/win64/deadlock.exe';game.parent.mkdir(parents=True);game.write_bytes(b'fake')
            self.assertEqual(steam_game(roots=[steam]),game.resolve())

    def test_sdk_copy_preserves_steam_and_excludes_shaders(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);game=root/'Steam/Deadlock/game/bin/win64/deadlock.exe'
            game.parent.mkdir(parents=True);game.write_bytes(b'game')
            citadel=game.parents[2]/'citadel';citadel.mkdir()
            (citadel/'pak01_dir.vpk').write_bytes(b'assets');(citadel/'shaders_test.vpk').write_bytes(b'shaders')
            sdk=root/'SDK';(sdk/'game/citadel').mkdir(parents=True)
            (sdk/'game/citadel/readonly_tools_asset_info.binOFF').write_bytes(b'info')
            count=populate_sdk(game,sdk,root/'receipt.json')
            self.assertEqual(count,1)
            self.assertEqual((sdk/'game/citadel/pak01_dir.vpk').read_bytes(),b'assets')
            self.assertFalse((sdk/'game/citadel/shaders_test.vpk').exists())
            self.assertTrue((sdk/'game/citadel/readonly_tools_asset_info.bin').is_file())
            self.assertEqual((citadel/'pak01_dir.vpk').read_bytes(),b'assets')
            self.assertEqual(populate_sdk(game,sdk,root/'receipt.json'),1)
            with self.assertRaises(ValueError):populate_sdk(game,game.parents[3],root/'bad.json')

    def test_every_automatic_asset_has_a_pin(self):
        lock=json.loads((Path(__file__).resolve().parents[1]/'config/downloads.lock.json').read_text())
        for asset in lock['assets'].values():
            self.assertTrue(asset['url'].startswith('https://'))
            self.assertRegex(asset['sha256'],r'^[a-f0-9]{64}$')
        self.assertIn('no independent digest',lock['csdk13']['checksum_policy'])


if __name__=='__main__':unittest.main()
