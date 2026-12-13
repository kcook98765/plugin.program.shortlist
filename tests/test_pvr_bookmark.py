import json
import unittest

from pvr_bookmark import PlaybackError, open_channel


class KodiRPC:
    def __init__(self):
        self.calls = []
        self.replies = {
            "PVR.GetClients": {"result": {"clients": [
                {"clientid": 10, "addonid": "pvr.iptvsimple", "instanceid": 1},
                {"clientid": 11, "addonid": "pvr.iptvsimple", "instanceid": 2},
            ]}},
            "PVR.GetChannels": {"result": {"channels": [
                {"channelid": 101, "clientid": 10, "uniqueid": 123, "label": "Shared"},
                {"channelid": 202, "clientid": 11, "uniqueid": 123, "label": "Shared"},
                {"channelid": 203, "clientid": 11, "uniqueid": 124, "label": "Shared"},
            ]}},
            "Player.Open": {"result": "OK"},
        }

    def __call__(self, request):
        call = json.loads(request)
        self.calls.append((call["method"], call["params"]))
        return json.dumps(self.replies[call["method"]])


class PVRBookmarkTest(unittest.TestCase):
    path = "pvr://channels/radio/Any%20group@-1/2@pvr.iptvsimple_123.pvr"

    def setUp(self):
        self.kodi = KodiRPC()

    def test_exact_radio_channel_with_duplicate_labels_and_uids(self):
        open_channel(self.kodi, self.path)
        self.assertEqual(self.kodi.calls[1][1]["channelgroupid"], "allradio")
        self.assertEqual(self.kodi.calls[-1], ("Player.Open", {"item": {"channelid": 202}}))

    def test_tv_uses_tv_group(self):
        open_channel(self.kodi, self.path.replace("/radio/", "/tv/"))
        self.assertEqual(self.kodi.calls[1][1]["channelgroupid"], "alltv")

    def test_legacy_matrix_path_resolves_only_unique_backend(self):
        clients = self.kodi.replies["PVR.GetClients"]["result"]["clients"]
        clients[:] = [{"clientid": 10, "addonid": "pvr.iptvsimple"}]
        open_channel(self.kodi, "pvr://channels/tv/All%20channels/pvr.iptvsimple_123.pvr")
        self.assertEqual(self.kodi.calls[-1][1]["item"]["channelid"], 101)

    def test_ambiguous_legacy_backend_never_tunes(self):
        with self.assertRaises(PlaybackError):
            open_channel(self.kodi, self.path.replace("/2@", "/"))
        self.assertEqual([method for method, _ in self.kodi.calls], ["PVR.GetClients"])

    def test_removed_channel_never_uses_display_name_fallback(self):
        with self.assertRaises(PlaybackError):
            open_channel(self.kodi, self.path.replace("_123", "_999"))
        self.assertNotIn("Player.Open", [method for method, _ in self.kodi.calls])

    def test_ambiguous_channel_never_tunes(self):
        channels = self.kodi.replies["PVR.GetChannels"]["result"]["channels"]
        channels.append(dict(channels[1], channelid=999))
        with self.assertRaises(PlaybackError):
            open_channel(self.kodi, self.path)
        self.assertNotIn("Player.Open", [method for method, _ in self.kodi.calls])

    def test_kodi_rejected_playback_propagates_failure(self):
        self.kodi.replies["Player.Open"] = {"error": {"message": "failed"}}
        with self.assertRaises(PlaybackError):
            open_channel(self.kodi, self.path)

    def test_pvr_folder_recording_and_non_pvr_paths_are_not_channels(self):
        for path in ("pvr://channels/tv/All@-1/", "pvr://recordings/tv/recording.pvr",
                     "plugin://example/path"):
            with self.subTest(path=path), self.assertRaises(PlaybackError):
                open_channel(self.kodi, path)
        self.assertFalse(self.kodi.calls)


if __name__ == "__main__":
    unittest.main()
