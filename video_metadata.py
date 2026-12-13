"""Preserve metadata supplied by Kodi without inferring types from paths."""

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
    item.date = tag.getPremiered()


def restore_video_identity(item):
    result = {'duration': _duration(getattr(item, 'duration', 0))}
    media_type = _media_type(getattr(item, 'media_type', ''))
    if media_type:
        result['mediatype'] = media_type
    date = getattr(item, 'date', '')
    if isinstance(date, str) and date:
        result['premiered'] = date
    return result
