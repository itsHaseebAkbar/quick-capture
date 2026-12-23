"""Exercise the standalone entry point without touching a live workspace."""
import importlib.machinery
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from apps.capture.store import load_captures


ENTRY = Path(__file__).resolve().parents[1] / 'app.pyw'


def load_entry():
    loader = importlib.machinery.SourceFileLoader('quick_capture_entry', str(ENTRY))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class StandaloneCaptureTests(unittest.TestCase):
    def test_direct_entry_saves_edits_and_restores_a_capture(self):
        module = load_entry()
        build = module.build_window
        errors = []
        visits = []

        with TemporaryDirectory(prefix='quick-capture-entry-', dir=ENTRY.parent / 'tests') as tmp:
            workspace = Path(tmp).resolve() / 'shared workspace'
            storage = workspace / 'writing-studio'

            def launch(root, actual_workspace):
                view = build(root, actual_workspace)

                def exercise():
                    try:
                        self.assertEqual(root.title(), 'Quick Capture')
                        self.assertTrue(view.winfo_ismapped())
                        self.assertEqual(actual_workspace, workspace)
                        self.assertEqual(view.library, storage)
                        self.assertFalse(storage.exists())

                        view._put_values(('Test capture', 'https://example.org/', 'First note'))
                        view.save_button.invoke()
                        initial, = load_captures(storage)
                        self.assertEqual(initial['title'], 'Test capture')

                        view.listing.selection_set(initial['id'])
                        view.begin_edit()
                        view._put_values(('Updated capture', '', 'Edited note'))
                        view.save_button.invoke()
                        view.listing.selection_set(initial['id'])
                        with patch('apps.capture.app.messagebox.askyesno', return_value=True):
                            view.trash_item()
                        self.assertTrue(load_captures(storage)[0]['deleted'])

                        view.toggle_trash()
                        view.listing.selection_set(initial['id'])
                        view.restore_item()
                        row, = load_captures(storage)
                        self.assertFalse(row.get('deleted', False))
                        self.assertEqual(row['title'], 'Updated capture')
                        self.assertEqual(row['notes'], 'Edited note')
                        visits.append(True)
                    except BaseException as exc:
                        errors.append(exc)
                    finally:
                        command = root.protocol('WM_DELETE_WINDOW')
                        root.tk.call(command)

                root.after(60, exercise)
                return view

            with patch.object(module, 'build_window', side_effect=launch):
                self.assertEqual(module.main(['--workspace', str(workspace)]), 0)
            if errors:
                raise errors[0]
            self.assertEqual(visits, [True])


if __name__ == '__main__':
    unittest.main()
