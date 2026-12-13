"""Versioned local JSON lists with one-time, non-destructive legacy import."""
import io
import json
import math
import os
import pickle
import re
import tempfile
from pathlib import Path

from shortlistitem import ShortlistItem


class StorageError(Exception):
    pass


_FIELDS = (
    'title', 'plot', 'plotoutline', 'duration', 'date', 'year', 'rating',
    'thumb', 'poster', 'fanart', 'filename', 'banner', 'clearart', 'clearlogo',
    'landscape', 'icon', 'isfolder', 'media_type',
)
_LIMIT = 16 * 1024 * 1024
_RESERVED = re.compile(r'(?i)^(?:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\.|$)')


class _LegacyReader(pickle.Unpickler):
    def find_class(self, module, name):
        if (module, name) == ('shortlistitem', 'ShortlistItem'):
            return ShortlistItem
        raise pickle.UnpicklingError('Unsupported legacy object')

    def persistent_load(self, pid):
        raise pickle.UnpicklingError('Persistent references are unsupported')


def _validated_name(name):
    if (not isinstance(name, str) or not name or len(name) > 120
            or name.strip() != name or name.endswith('.') or name.startswith('.')
            or any(ord(c) < 32 or c in '/\\<>:"|?*' for c in name)
            or _RESERVED.match(name)):
        raise StorageError('Invalid list name')
    return name.lower()


def _record(value):
    if type(value) is not dict or not isinstance(value.get('filename'), str):
        raise StorageError('Invalid bookmark')
    if set(value) - set(_FIELDS):
        raise StorageError('Unsupported bookmark field')
    record = {}
    for key, field in value.items():
        if type(field) not in (str, int, bool, float, type(None)):
            raise StorageError('Invalid bookmark field')
        if type(field) is float and not math.isfinite(field):
            field = 0.0
        if field is not None:
            record[key] = field
    return record


def _read_bytes(path):
    if path.is_symlink():
        raise StorageError('List must be a regular profile file')
    with path.open('rb') as handle:
        data = handle.read(_LIMIT + 1)
    if len(data) > _LIMIT:
        raise StorageError('List exceeds the size limit')
    return data


def _legacy_records(path):
    try:
        file = io.BytesIO(_read_bytes(path))
        raw = _LegacyReader(file).load()
        if file.read(1):
            raise StorageError('Unexpected trailing legacy data')
        if type(raw) is not list or any(type(item) is not ShortlistItem for item in raw):
            raise StorageError('Invalid legacy list')
        return [_record(vars(item)) for item in raw]
    except (EOFError, pickle.UnpicklingError, ValueError, TypeError,
            OverflowError, RecursionError) as exc:
        raise StorageError('Unable to read legacy list') from exc


def _write_records(path, records):
    data = (json.dumps({'version': 1, 'items': records}, ensure_ascii=False,
                       allow_nan=False, indent=2) + '\n').encode('utf-8')
    if len(data) > _LIMIT:
        raise StorageError('List exceeds the size limit')
    if path.is_symlink():
        raise StorageError('List must be a regular profile file')
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.pending-', delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
            file.close()
            os.replace(temporary, path)
        finally:
            if temporary.exists():
                temporary.unlink()


class ListStore:
    def __init__(self, profile):
        self.profile = Path(profile)
        self.directory = self.profile / 'lists-v1'

    def _ready(self):
        if self.directory.is_symlink():
            raise StorageError('Unsupported list directory')
        if self.directory.is_dir():
            return
        self.profile.mkdir(parents=True, exist_ok=True)
        # Publish the full set together; a failed import leaves the old data intact.
        with tempfile.TemporaryDirectory(prefix='.migration-', dir=self.profile) as staging:
            staged = Path(staging) / 'lists'
            staged.mkdir(mode=0o700)
            sources = sorted(self.profile.glob('*.db'))
            names = set()
            for path in sources:
                name = _validated_name(path.stem)
                if name in names:
                    raise StorageError('Conflicting legacy list names')
                names.add(name)
                _write_records(staged / (name + '.json'), _legacy_records(path))
            if not sources:
                _write_records(staged / 'shortlist.json', [])
            if self.directory.is_symlink():
                raise StorageError('Unsupported list directory')
            try:
                staged.rename(self.directory)
            except OSError:
                # Another Kodi invocation may have completed the same import.
                if not self.directory.is_dir() or self.directory.is_symlink():
                    raise

    def _path(self, name):
        name = _validated_name(name)
        self._ready()
        return self.directory / (name + '.json')

    def names(self):
        self._ready()
        names = []
        for path in self.directory.glob('*.json'):
            if path.is_symlink() or not path.is_file():
                continue
            name = path.stem
            pretty = name.title()
            names.append(pretty if pretty.lower() == name else name)
        if not names:
            self.create('shortlist')
            return ['Shortlist']
        return sorted(names, key=str.casefold)

    def load(self, name):
        path = self._path(name)
        if not path.exists() and not path.is_symlink():
            return None
        try:
            data = json.loads(_read_bytes(path).decode('utf-8'))
            if (type(data) is not dict or type(data.get('version')) is not int
                    or data['version'] != 1 or type(data.get('items')) is not list):
                raise StorageError('Unsupported list format')
            items = []
            for entry in data['items']:
                item = ShortlistItem()
                vars(item).update(_record(entry))
                items.append(item)
            return items
        except (ValueError, RecursionError) as exc:
            raise StorageError('Unable to read list') from exc

    def save(self, name, items):
        _write_records(self._path(name), [_record(vars(item)) for item in items])

    def create(self, name):
        path = self._path(name)
        if path.exists() or path.is_symlink():
            raise StorageError('A list with that name already exists')
        _write_records(path, [])

    def delete(self, name):
        path = self._path(name)
        if path.is_symlink():
            raise StorageError('List must be a regular profile file')
        path.unlink()

    def rename(self, old, new):
        source, target = self._path(old), self._path(new)
        if source.is_symlink() or target.is_symlink():
            raise StorageError('List must be a regular profile file')
        if source == target:
            return
        if target.exists():
            raise StorageError('A list with that name already exists')
        source.rename(target)
