"""Exercise the standalone entry without touching a live workspace."""
import importlib.machinery
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from quick_capture.records import load_captures

ENTRY = Path(__file__).resolve().parents[1] / 'app.pyw'


def load_entry():
    loader = importlib.machinery.SourceFileLoader('quick_capture_entry', str(ENTRY))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class StandaloneCaptureTests(unittest.TestCase):
    def test_direct_entry_smoke_saves_edits_and_restores(self):
        module = load_entry()
        with TemporaryDirectory(prefix='quick-capture-entry-', dir=ENTRY.parent / 'tests') as tmp:
            workspace = Path(tmp).resolve() / 'test workspace'
            self.assertEqual(module.main(['--smoke-test', '--workspace', str(workspace)]), 0)
            self.assertEqual(json.loads((workspace / 'smoke-result.json').read_text('utf-8'))['status'], 'passed')
            row, = load_captures(workspace / 'writing-studio')
            self.assertEqual(row['title'], 'Edited test')
            self.assertFalse(row.get('deleted'))

    def test_smoke_refuses_existing_nonempty_workspace(self):
        module = load_entry()
        with TemporaryDirectory(prefix='quick-capture-entry-', dir=ENTRY.parent / 'tests') as tmp:
            workspace = Path(tmp).resolve()
            marker = workspace / 'existing.txt'
            marker.write_text('Keep', encoding='utf-8')
            self.assertEqual(module.main(['--smoke-test', '--workspace', str(workspace)]), 2)
            self.assertEqual(marker.read_text('utf-8'), 'Keep')
            self.assertEqual(list(workspace.iterdir()), [marker])
            self.assertEqual(module.main(['--smoke-test']), 2)

    def test_frozen_defaults_are_app_specific_and_outside_bundle(self):
        module = load_entry()
        with TemporaryDirectory(prefix='quick-capture-entry-', dir=ENTRY.parent / 'tests') as tmp:
            directory = Path(tmp).resolve()
            exe = directory / 'Quick Capture.exe'
            with patch.object(module.sys, 'frozen', True, create=True), patch.object(module.sys, 'executable', str(exe)):
                self.assertEqual(module.default_workspace(), directory / 'Quick Capture Data')
                with patch.object(module.tempfile, 'NamedTemporaryFile', side_effect=PermissionError), patch.dict(module.os.environ, LOCALAPPDATA=str(directory / 'LocalAppData')):
                    self.assertEqual(module.default_workspace(), directory / 'LocalAppData' / 'Quick Capture')


if __name__ == '__main__':
    unittest.main()
