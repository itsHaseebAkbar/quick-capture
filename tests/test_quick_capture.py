"""Quick Capture's standalone persistence and shared-workspace protocol."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from quick_capture.persistence import JOURNAL, atomic_write, encode
from quick_capture.records import (
    CAPTURES, add_capture, attach_capture, load_captures, set_capture_deleted,
    update_capture, validate_captures,
)


class QuickCaptureTests(unittest.TestCase):
    def setUp(self):
        tests = Path(__file__).resolve().parent
        parent = self.enterContext(TemporaryDirectory(prefix='quick-capture-tests-', dir=tests))
        self.parent = Path(parent).resolve()
        self.enterContext(patch('socket.create_connection', side_effect=AssertionError('Network disabled')))
        self.enterContext(patch('socket.getaddrinfo', side_effect=AssertionError('Network disabled')))

    def test_existing_workspace_backup_records_round_trip(self):
        origin = self.parent / 'original'
        original = add_capture(origin, 'Field notes', 'https://example.org/', 'Methods')
        document = {'id': 'synthetic-episode', 'body': 'Unaffected narration',
                    'notes': 'Unaffected notes', 'sources': [], 'versions': []}
        self.assertTrue(attach_capture(document, original))
        self.assertFalse(attach_capture(document, original))
        backup = {'format': 'writing-studio', 'schemaVersion': 1, 'documents': [document],
                  'captures': load_captures(origin)}
        # Exercise the same JSON representation a companion app can put in its
        # workspace backup; restoration consumes the canonical captures list.
        restored = json.loads(encode(backup))
        destination = self.parent / 'relocated'
        atomic_write(destination / CAPTURES, encode(validate_captures(restored['captures'])))
        self.assertEqual(load_captures(destination), [original])
        self.assertEqual(restored['documents'], [document])
        self.assertFalse(attach_capture(restored['documents'][0], original))
        self.assertEqual(json.loads((destination / CAPTURES).read_text('utf-8')), [original])

    def test_edit_and_trash_preserve_reference_snapshot(self):
        root = self.parent / 'workspace'
        original = add_capture(root, 'Original title', 'https://example.org/', 'Original note')
        document = {'sources': []}
        self.assertTrue(attach_capture(document, original))
        snapshot = json.loads(encode(document))
        edited = update_capture(root, original['id'], 'Edited title', '', 'Edited note')
        self.assertEqual(edited['id'], original['id'])
        self.assertEqual(edited['createdAt'], original['createdAt'])
        self.assertEqual(load_captures(root), [edited])
        self.assertEqual(document, snapshot)
        set_capture_deleted(root, original['id'], True)
        with self.assertRaises(ValueError):
            attach_capture({'sources': []}, load_captures(root)[0])
        self.assertTrue(load_captures(root)[0]['deleted'])
        self.assertEqual(document, snapshot)
        set_capture_deleted(root, original['id'], False)
        restored, = load_captures(root)
        self.assertNotIn('deleted', restored)
        self.assertEqual(restored, edited)
        self.assertFalse(attach_capture(document, restored))

    def test_pending_restore_journal_blocks_writes_and_keeps_existing_records(self):
        root = self.parent / 'workspace'
        previous = add_capture(root, 'Original capture', notes='Do not overwrite')
        journal = {'changes': {CAPTURES: []}}
        (root / JOURNAL).write_text(encode(journal), encoding='utf-8')
        with self.assertRaises(OSError):
            update_capture(root, previous['id'], 'Replacement', notes='Blocked')
        self.assertEqual(load_captures(root), [previous])
        self.assertEqual(json.loads((root / JOURNAL).read_text('utf-8')), journal)

    def test_invalid_link_does_not_change_storage(self):
        root = self.parent / 'workspace'
        original = add_capture(root, 'Title', notes='Text')
        before = (root / CAPTURES).read_bytes()
        with self.assertRaises(ValueError):
            update_capture(root, original['id'], 'Replacement', 'not-a-link', 'Do not save')
        self.assertEqual((root / CAPTURES).read_bytes(), before)
        self.assertEqual(load_captures(root), [original])

    def test_existing_unicode_capture_and_soft_delete_roundtrip(self):
        root = self.parent / 'workspace'
        existing = {'id': 'existing', 'title': 'Résumé', 'url': '', 'notes': 'Existing note',
                    'createdAt': '2026-12-23T00:00:00+00:00', 'deleted': True}
        atomic_write(root / CAPTURES, encode([existing]))
        self.assertEqual(load_captures(root), [existing])
        restored = set_capture_deleted(root, existing['id'], False)
        self.assertNotIn('deleted', restored)
        self.assertEqual(load_captures(root), [restored])
        self.assertTrue((root / CAPTURES).read_bytes().endswith(b'\n'))

    def test_atomic_write_clears_temporary_file(self):
        root = self.parent / 'workspace'
        first = add_capture(root, 'First', notes='One')
        second = add_capture(root, 'Second', notes='Two')
        self.assertEqual(load_captures(root), [first, second])
        self.assertFalse(list(root.glob('.capture-*.tmp')))


if __name__ == '__main__':
    unittest.main()
