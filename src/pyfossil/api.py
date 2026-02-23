from __future__ import annotations

import os
from typing import Any, Optional

from .bst import ImmutableBSTEngine
from .errors import DatabaseClosedError
from .serializer import BytesSerializer, Serializer
from .storage import Storage


class FossilDB:
    def __init__(self, engine: ImmutableBSTEngine, serializer: Serializer):
        self._engine = engine
        self._serializer = serializer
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
    return FossilDB(engine=engine, serializer=serializer)


def _key_to_bytes(key: str | bytes) -> bytes:
    if isinstance(key, bytes):
        return key
    if isinstance(key, str):
        return key.encode("utf-8")
    raise TypeError("key must be str or bytes")
