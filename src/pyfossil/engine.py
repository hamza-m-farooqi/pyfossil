from __future__ import annotations

from typing import Protocol


class Engine(Protocol):
    def get(self, key: bytes) -> bytes:
        ...

    def set(self, key: bytes, value: bytes) -> None:
        ...

    def delete(self, key: bytes) -> None:
        ...

    def commit(self) -> None:
        ...

    def close(self) -> None:
        ...
