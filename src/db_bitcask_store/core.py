"""Bitcask-style append-only log KV store with keydir and merge compaction."""

from __future__ import annotations

import json
import os
import struct
from pathlib import Path

_HEADER = struct.Struct(">I")


class BitcaskStore:
    def __init__(self, directory):
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.keydir = {}
        self._replay()

    def _data_files(self):
        return sorted(self.dir.glob("data-*.log"), key=lambda p: p.name)

    def _replay(self):
        for path in self._data_files():
            data = path.read_bytes()
            offset = 0
            while offset + 4 <= len(data):
                (length,) = _HEADER.unpack_from(data, offset)
                start = offset + 4
                if start + length > len(data):
                    break
                key, value = json.loads(data[start : start + length].decode("utf-8"))
                if value is None:
                    self.keydir.pop(key, None)
                else:
                    self.keydir[key] = (str(path), start, length)
                offset = start + length

    def _active_file(self):
        files = self._data_files()
        return files[-1] if files else self.dir / "data-000001.log"

    def put(self, key, value):
        key = str(key)
        payload = json.dumps([key, value], separators=(",", ":")).encode("utf-8")
        path = self._active_file()
        data = path.read_bytes() if path.exists() else b""
        offset = len(data)
        with open(path, "ab") as handle:
            handle.write(_HEADER.pack(len(payload)) + payload)
            handle.flush()
            os.fsync(handle.fileno())
        self.keydir[key] = (str(path), offset + 4, len(payload))

    def get(self, key, default=None):
        entry = self.keydir.get(str(key))
        if entry is None:
            return default
        path, start, length = entry
        with open(path, "rb") as handle:
            handle.seek(start)
            _k, value = json.loads(handle.read(length).decode("utf-8"))
        return value

    def delete(self, key):
        key = str(key)
        payload = json.dumps([key, None], separators=(",", ":")).encode("utf-8")
        path = self._active_file()
        with open(path, "ab") as handle:
            handle.write(_HEADER.pack(len(payload)) + payload)
            handle.flush()
            os.fsync(handle.fileno())
        self.keydir.pop(key, None)

    def merge(self):
        """Rewrite live entries into one fresh data file; drop tombstones/stale."""
        live = {k: self.get(k) for k in self.keydir}
        for path in self._data_files():
            path.unlink(missing_ok=True)
        self.keydir = {}
        fresh = self.dir / "data-000001.log"
        offset = 0
        with open(fresh, "wb") as handle:
            for key in sorted(live):
                payload = json.dumps([key, live[key]], separators=(",", ":")).encode("utf-8")
                handle.write(_HEADER.pack(len(payload)) + payload)
                self.keydir[key] = (str(fresh), offset + 4, len(payload))
                offset += 4 + len(payload)
            handle.flush()
            os.fsync(handle.fileno())
        return {"entries": len(live), "files": len(self._data_files())}

    def keys(self):
        return sorted(self.keydir)

    def __len__(self):
        return len(self.keydir)
