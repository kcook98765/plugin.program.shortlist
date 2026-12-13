from types import SimpleNamespace
import unittest

from video_metadata import capture_video_identity, restore_video_identity


class BookmarkMetadataTest(unittest.TestCase):
    def test_video_type_runtime_and_date_round_trip(self):
        item = SimpleNamespace()
        tag = SimpleNamespace(getMediaType=lambda: 'movie',
                              getDuration=lambda: 125,
                              getPremiered=lambda: '01/02/2026',
                              getPremieredAsW3C=lambda: '2026-01-02')
        capture_video_identity(item, tag, 'video', '42')
        self.assertEqual(restore_video_identity(item),
                         dict(mediatype='movie', duration=125, premiered='2026-01-02'))

    def test_older_tag_uses_focused_type_and_runtime_when_present(self):
        item = SimpleNamespace()
        capture_video_identity(item, SimpleNamespace(getPremiered=lambda: ''), 'episode', '44')
        self.assertEqual(restore_video_identity(item), dict(mediatype='episode', duration=44))

    def test_old_bookmark_without_media_type_preserves_date_and_runtime(self):
        self.assertEqual(restore_video_identity(SimpleNamespace(date='2000-01-01', duration='89')),
                         dict(duration=89, premiered='2000-01-01'))

    def test_unknown_type_is_not_guessed(self):
        item = SimpleNamespace()
        capture_video_identity(item, SimpleNamespace(getPremiered=lambda: ''), 'unknown', '-15')
        self.assertEqual(restore_video_identity(item), dict(duration=0))

    def test_ambiguous_legacy_local_date_is_not_reinterpreted(self):
        self.assertEqual(restore_video_identity(SimpleNamespace(date='07/06/2020')),
                         dict(duration=0))
