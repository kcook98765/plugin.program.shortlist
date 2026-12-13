"""Preserve metadata supplied by Kodi without inferring types from paths."""

from datetime import date


_VIDEO_TYPES = ('movie', 'set', 'tvshow', 'season', 'episode', 'musicvideo', 'video')


def _media_type(value):
    return value if isinstance(value, str) and value in _VIDEO_TYPES else ''


def _duration(value):
    if isinstance(value, int) and not isinstance(value, bool):
        return max(value, 0)
    if isinstance(value, str) and value.isascii() and value.isdecimal() and len(value) < 10:
        return int(value)
    return 0


def capture_video_identity(item, tag, focused_type, legacy_duration):
    item.media_type = _media_type(getattr(tag, 'getMediaType', lambda: '')()) or _media_type(focused_type)
    item.duration = _duration(getattr(tag, 'getDuration', lambda: 0)()) or _duration(legacy_duration)
    iso_getter = getattr(tag, 'getPremieredAsW3C', None)
    item.date = iso_getter() if iso_getter else tag.getPremiered()


def restore_video_identity(item):
    result = {'duration': _duration(getattr(item, 'duration', 0))}
    media_type = _media_type(getattr(item, 'media_type', ''))
    if media_type:
        result['mediatype'] = media_type
    premiered = getattr(item, 'date', '')
    if isinstance(premiered, str):
        try:
            parsed = date.fromisoformat(premiered)
        except ValueError:
            pass
        else:
            if parsed.isoformat() == premiered:
                result['premiered'] = premiered
    return result
