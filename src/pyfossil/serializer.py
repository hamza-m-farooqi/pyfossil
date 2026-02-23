import json
from typing import Protocol, Any


class Serializer(Protocol):
    def dumps(self, value: Any) -> bytes:
        ...

    def loads(self, data: bytes) -> Any:
        ...


class BytesSerializer:
    def dumps(self, value: bytes) -> bytes:
        if not isinstance(value, (bytes, bytearray, memoryview)):
            raise TypeError("BytesSerializer expects bytes-like values")
        return bytes(value)

    def loads(self, data: bytes) -> bytes:
        return data


class JSONSerializer:
    def dumps(self, value: Any) -> bytes:
        return json.dumps(value, separators=(",", ":")).encode("utf-8")

    def loads(self, data: bytes) -> Any:
        return json.loads(data.decode("utf-8"))
