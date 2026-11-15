import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from install_skills import install
from materialize_runtime import materialize, render_tree
from doctor import inspect


class PackageTests(unittest.TestCase):
    def config(self, root):
        config = json.loads((ROOT / 'config/machine.example.json').read_text())
        config['runtime_root'] = str(root / 'runtime')
        config['project_root'] = str(root / 'scenes')
        config['sdk_root'] = str(root / 'sdk')
        config['resource_desk'] = str(root / 'shared-desk')
        return config

    def test_both_install_destinations_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for agent, directory in [('codex', '.agents'), ('claude', '.claude')]:
                paths = install(agent, 'project', root)
                self.assertEqual(len(paths), 2)
                skill = root / directory / 'skills/s2fm-deadlock/SKILL.md'
                self.assertTrue(skill.is_file())
                before = skill.read_bytes()
                with self.assertRaises(FileExistsError):
                    install(agent, 'project', root)
                self.assertEqual(skill.read_bytes(), before)

    def test_dry_run_has_no_side_effects(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / 'uncreated'
            install('codex', 'project', project, dry_run=True)
            self.assertFalse(project.exists())
            cfg = self.config(Path(folder))
            self.assertGreater(materialize(cfg, True), 30)
            self.assertFalse(Path(cfg['runtime_root']).exists())

    def test_missing_project_rejected(self):
        with self.assertRaises(ValueError):
            install('codex', 'project')

    def test_relocation_and_shared_resource_queue(self):
        with tempfile.TemporaryDirectory() as folder:
            config = self.config(Path(folder))
            outputs = render_tree(config)
            self.assertIn(config['project_root'].replace('\\', '/'), outputs['s2fm-file-mcp/server.py'])
            self.assertIn(config['resource_desk'].replace('\\', '/'), outputs['s2fm-file-mcp/native_client.py'])
            self.assertIn('D:/SteamLibrary/steamapps/common/Deadlock/game/citadel/pak01_dir.vpk', outputs['s2fm-file-mcp/source2_assets.py'])
            self.assertNotIn('@PROJECT@', ''.join(outputs.values()))
            count = materialize(config)
            runtime = Path(config['runtime_root'])
            self.assertEqual(len(outputs), count)
            self.assertTrue((runtime / 's2fm-file-mcp/native/bridge.c').is_file())
            self.assertFalse(Path(config['sdk_root']).exists())
            self.assertFalse(Path(config['resource_desk']).exists())
            with self.assertRaises(FileExistsError):
                materialize(config)

    def test_unsafe_path_rejected_before_writes(self):
        with tempfile.TemporaryDirectory() as folder:
            cfg = self.config(Path(folder))
            cfg['sdk_root'] = "D:/bad'quote"
            with self.assertRaises(ValueError):
                materialize(cfg)
            self.assertFalse(Path(cfg['runtime_root']).exists())

    def test_existing_unicode_queue_can_be_reused(self):
        with tempfile.TemporaryDirectory() as folder:
            cfg = self.config(Path(folder))
            cfg['resource_desk'] = 'D:/локальные инструменты/resource-desk'
            output = render_tree(cfg)
            self.assertIn(cfg['resource_desk'], output['s2fm-file-mcp/native_client.py'])
            self.assertIn(cfg['resource_desk'], output['s2fm-file-mcp/momask_backend.py'])

    def test_doctor_missing_is_failure_without_processes(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch('subprocess.Popen', side_effect=AssertionError('must not launch')):
                report = inspect(self.config(Path(folder)), 's2fm', require_windows=False)
            self.assertFalse(report['ok'])
            self.assertFalse(report['gpu_started'])
            self.assertFalse(report['runtime_compatibility_tested'])

    def test_doctor_rejects_changed_adapter_tag(self):
        cfg = {'dolly_tag':'v99', 'source_tag':'v99', 'bundle_tag':'v99'}
        report = inspect(cfg, 'replay', require_windows=False)
        adapter = next(c for c in report['checks'] if c['check'] == 'recorder adapter')
        self.assertFalse(adapter['ok'])

    def test_replay_rank_uses_real_roster(self):
        source = ROOT / 'skills/deadlock-reels/scripts/reel.py'
        spec = importlib.util.spec_from_file_location('reel', source)
        reel = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(reel)
        index = {'abi':1,'players':[{'id':7,'name':'test'}], 'kills':[{'tick':100,'killer':7,'victim':8}], 'total_ticks':1000}
        with self.assertRaises(ValueError):
            reel.rank(index, 9, 64)
        self.assertTrue(reel.rank(index, 7, 64))
        self.assertIn('libx264', reel.video_encoder({'video_encoder':'libx264'}, True))
        self.assertNotIn('h264_nvenc', reel.video_encoder({'video_encoder':'libx264'}))
        with self.assertRaises(ValueError):
            reel.video_encoder({'video_encoder':'unknown'})


if __name__ == '__main__':
    unittest.main()
