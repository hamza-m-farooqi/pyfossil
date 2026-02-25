from __future__ import annotations

import os
from typing import Any, Optional

from .bst import ImmutableBSTEngine
from .errors import DatabaseClosedError
from .serializer import BytesSerializer, Serializer
from .storage import Storage, SUPERBLOCK_SIZE


class FossilDB:
    def __init__(self, engine: ImmutableBSTEngine, serializer: Serializer, path: str):
        self._engine = engine
        self._serializer = serializer
        self._path = path
        self._closed = False

    def __getitem__(self, key: str | bytes) -> Any:
        self._assert_open()
        key_bytes = _key_to_bytes(key)
        raw = self._engine.get(key_bytes)
        return self._serializer.loads(raw)

    def __setitem__(self, key: str | bytes, value: Any) -> None:
        self._assert_open()
        key_bytes = _key_to_bytes(key)
        raw = self._serializer.dumps(value)
        self._engine.set(key_bytes, raw)

    def __delitem__(self, key: str | bytes) -> None:
        self._assert_open()
        key_bytes = _key_to_bytes(key)
        self._engine.delete(key_bytes)

    def commit(self) -> None:
        self._assert_open()
        self._engine.commit()

    def close(self) -> None:
        if not self._closed:
            self._engine.close()
            self._closed = True

    def stats(self) -> dict:
        self._assert_open()
        stats = self._engine._storage.stats()
        data_size = max(0, stats.file_size - SUPERBLOCK_SIZE)
        live_bytes = self._engine.live_bytes()
        fragmentation = 0.0
        if data_size > 0:
            fragmentation = max(0.0, 1.0 - (live_bytes / data_size))
        return {
            "file_size": stats.file_size,
            "root_entries": stats.root_entries,
            "live_bytes": live_bytes,
            "fragmentation": round(fragmentation, 6),
        }

    def verify(self) -> dict:
        self._assert_open()
        return self._engine._storage.verify_records()

    def compact(self, target_path: Optional[str] = None) -> str:
        self._assert_open()
        if self._path is None:
            raise ValueError("Database path unknown")
        temp_path = target_path or f"{self._path}.compact"
        with open(temp_path, "w+b") as f:
            new_storage = Storage(f, fsync=self._engine._storage.fsync)
            new_root = self._engine.compact_into(new_storage)
            new_storage.commit_root_address(new_root.address)
            new_storage.close()
        if target_path is None:
            self.close()
            os.replace(temp_path, self._path)
            reopened = connect(self._path, serializer=self._serializer, fsync=self._engine._storage.fsync)
            self._engine = reopened._engine
            self._closed = False
        return temp_path

    def _assert_open(self) -> None:
        if self._closed:
            raise DatabaseClosedError("Database is closed")

    def __enter__(self) -> "FossilDB":
        self._assert_open()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


def connect(path: str, serializer: Optional[Serializer] = None, fsync: bool = True) -> FossilDB:
    if serializer is None:
        serializer = BytesSerializer()
    try:
        f = open(path, "r+b")
    except FileNotFoundError:
        fd = os.open(path, os.O_RDWR | os.O_CREAT)
        f = os.fdopen(fd, "r+b")
    storage = Storage(f, fsync=fsync)
    engine = ImmutableBSTEngine(storage)
    return FossilDB(engine=engine, serializer=serializer, path=path)


def _key_to_bytes(key: str | bytes) -> bytes:
    if isinstance(key, bytes):
        return key
    if isinstance(key, str):
        return key.encode("utf-8")
    raise TypeError("key must be str or bytes")
