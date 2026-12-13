import json
import pickle
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from list_storage import ListStore, StorageError
from shortlistitem import ShortlistItem


def bookmark(title, filename, folder=False):
    item = ShortlistItem()
    item.title = title
    item.filename = filename
    item.isfolder = folder
    return item


class ListStorageTest(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.root = Path(root.name)
        self.store = ListStore(self.root)

    def legacy(self, name, items):
        path = self.root / (name + '.db')
        path.write_bytes(pickle.dumps(items, protocol=4))
        return path

    def test_fresh_profile_writes_readable_utf8_json(self):
        self.assertEqual(self.store.names(), ['Shortlist'])
        self.store.save('Shortlist', [bookmark('Amélie', 'plugin://example/movie')])
        path = self.root / 'lists-v1' / 'shortlist.json'
        contents = path.read_text(encoding='utf-8')
        self.assertIn('Amélie', contents)
        self.assertEqual(json.loads(contents)['version'], 1)
        self.assertEqual(self.store.load('Shortlist')[0].title, 'Amélie')

    def test_migration_preserves_names_order_links_art_and_legacy_defaults(self):
        video = bookmark('Second', 'plugin://fixture/video?x=1')
        del video.isfolder  # Original releases did not record the folder flag.
        video.poster = 'special://fixture/poster.png'
        video.rating = 8.5
        video.date = '2020-07-06'
        video.media_type = 'movie'
        folder = bookmark('First', 'plugin://fixture/folder/', True)
        legacy = self.legacy('weekend', [video, folder])
        self.legacy('empty', [])
        original = legacy.read_bytes()
        self.assertEqual(self.store.names(), ['Empty', 'Weekend'])
        self.assertEqual(self.store.load('Empty'), [])
        items = self.store.load('Weekend')
        self.assertEqual([vars(item) for item in items], [vars(video), vars(folder)])
        self.assertFalse(items[0].isfolder)
        self.assertEqual(legacy.read_bytes(), original)

    def test_rename_delete_and_reopen_do_not_restore_legacy_snapshot(self):
        original = self.legacy('weekend', [bookmark('Old', '/fixture/video.mkv')])
        snapshot = original.read_bytes()
        self.store.rename('Weekend', 'New list')
        self.store.create('Extra')
        self.store.delete('New list')
        reopened = ListStore(self.root)
        self.assertEqual(reopened.names(), ['Extra'])
        self.assertIsNone(reopened.load('Weekend'))
        self.assertEqual(original.read_bytes(), snapshot)

    def test_collision_does_not_overwrite_existing_list(self):
        self.store.create('Other')
        list_data = [bookmark('Keep', '/fixture/video.mkv')]
        self.store.save('Other', list_data)
        with self.assertRaises(StorageError):
            self.store.rename('Shortlist', 'Other')
        with self.assertRaises(StorageError):
            self.store.create('OTHER')
        self.assertEqual(self.store.load('Other')[0].title, 'Keep')
        self.assertEqual(self.store.load('Shortlist'), [])

    def test_partial_migration_failure_never_publishes_or_overwrites(self):
        good = self.legacy('good', [bookmark('Original', '/fixture/video.mkv')])
        bad = self.root / 'invalid.db'
        bad.write_bytes(b'not a valid list')
        original = good.read_bytes()
        with self.assertRaises(StorageError):
            self.store.names()
        self.assertFalse(self.store.directory.exists())
        self.assertEqual(good.read_bytes(), original)
        self.assertEqual(bad.read_bytes(), b'not a valid list')

    def test_future_schema_is_not_reimported_or_touched(self):
        legacy = self.legacy('weekend', [])
        self.store.names()
        current = self.store.directory / 'weekend.json'
        payload = b'{"version": 8, "items": []}'
        current.write_bytes(payload)
        with self.assertRaises(StorageError):
            self.store.load('Weekend')
        self.assertEqual(current.read_bytes(), payload)
        self.assertTrue(legacy.exists())

    def test_failed_replacement_keeps_prior_contents(self):
        self.store.names()
        current = self.store.directory / 'shortlist.json'
        body = current.read_bytes()
        with patch('list_storage.os.replace', side_effect=OSError('disk write failed')):
            with self.assertRaises(OSError):
                self.store.save('Shortlist', [bookmark('New', 'plugin://fixture/video')])
        self.assertEqual(current.read_bytes(), body)
        self.assertEqual(list(self.store.directory.glob('.pending-*')), [])
