"""Resolve a saved Kodi PVR channel path without guessing by display name."""
import json
import re

_CHANNEL = re.compile(
    r"pvr://channels/(tv|radio)/[^/?#]+/"
    r"(?:(\d+)@)?([a-zA-Z0-9.-]+)_(\d+)\.pvr"
)


class PlaybackError(Exception):
    pass


def _rpc(execute, method, params):
    try:
        reply = json.loads(execute(json.dumps(
            {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        )))
    except (TypeError, ValueError, RuntimeError):
        raise PlaybackError from None
    if not isinstance(reply, dict) or "error" in reply or "result" not in reply:
        raise PlaybackError
    return reply["result"]


def _entries(execute, method, params, key):
    result = _rpc(execute, method, params)
    if not isinstance(result, dict) or not isinstance(result.get(key), list):
        raise PlaybackError
    return [entry for entry in result[key] if isinstance(entry, dict)]


def open_channel(execute, path):
    match = _CHANNEL.fullmatch(path)
    if not match:
        raise PlaybackError
    medium, instance, addon, uid = match.groups()
    clients = _entries(execute, "PVR.GetClients", {}, "clients")
    # Old Matrix paths do not carry an instance ID. Never choose by name.
    matching = [entry for entry in clients if entry.get("addonid") == addon and
                (instance is None or entry.get("instanceid") == int(instance))]
    if len(matching) != 1:
        raise PlaybackError
    client_id = matching[0].get("clientid")
    if type(client_id) is not int or client_id < 0:
        raise PlaybackError
    channels = _entries(execute, "PVR.GetChannels", {
        "channelgroupid": "alltv" if medium == "tv" else "allradio",
        "properties": ["clientid", "uniqueid"],
    }, "channels")
    matching = [entry for entry in channels if entry.get("clientid") == client_id and
                entry.get("uniqueid") == int(uid)]
    if len(matching) != 1:
        raise PlaybackError
    channel_id = matching[0].get("channelid")
    if type(channel_id) is not int or channel_id <= 0:
        raise PlaybackError
    if _rpc(execute, "Player.Open", {"item": {"channelid": channel_id}}) != "OK":
        raise PlaybackError
