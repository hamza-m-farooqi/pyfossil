import os
import struct
import zlib
from dataclasses import dataclass
from typing import BinaryIO

import portalocker

from .errors import CorruptRecordError

SUPERBLOCK_SIZE = 4096
SUPERBLOCK_MAGIC = b"PYFOSSIL"
SUPERBLOCK_VERSION = 1
SUPERBLOCK_FORMAT = "<8sIQQ"
SUPERBLOCK_OFF_ROOT = 16

RECORD_MAGIC = b"PFDB"
RECORD_HEADER_FORMAT = "<4sII"
RECORD_HEADER_SIZE = struct.calcsize(RECORD_HEADER_FORMAT)


@dataclass
class StorageStats:
    file_size: int


class Storage:
    def __init__(self, file: BinaryIO, fsync: bool = True):
        self._f = file
        self._fsync = fsync
        self.locked = False
        self._ensure_superblock()

    @property
    def closed(self) -> bool:
        return self._f.closed

    def lock(self) -> bool:
        if not self.locked:
            portalocker.lock(self._f, portalocker.LOCK_EX)
            self.locked = True
            return True
        return False

    def unlock(self) -> None:
        if self.locked:
            portalocker.unlock(self._f)
            self.locked = False

    def _ensure_superblock(self) -> None:
        self._f.seek(0, os.SEEK_END)
        size = self._f.tell()
        if size == 0:
            self._write_superblock(root_address=0)
        else:
            self._f.seek(0)
            data = self._f.read(struct.calcsize(SUPERBLOCK_FORMAT))
            if len(data) < struct.calcsize(SUPERBLOCK_FORMAT):
                raise CorruptRecordError("Superblock is truncated")
            magic, version, root_address, _reserved = struct.unpack(
                SUPERBLOCK_FORMAT, data
            )
            if magic != SUPERBLOCK_MAGIC or version != SUPERBLOCK_VERSION:
                raise CorruptRecordError("Superblock is invalid")
            if size < SUPERBLOCK_SIZE:
                raise CorruptRecordError("Superblock size is invalid")

    def _write_superblock(self, root_address: int) -> None:
        self._f.seek(0)
        data = struct.pack(
            SUPERBLOCK_FORMAT, SUPERBLOCK_MAGIC, SUPERBLOCK_VERSION, root_address, 0
        )
        self._f.write(data)
        if self._f.tell() < SUPERBLOCK_SIZE:
            self._f.write(b"\x00" * (SUPERBLOCK_SIZE - self._f.tell()))
        self._f.flush()
        if self._fsync:
            os.fsync(self._f.fileno())

    def get_root_address(self) -> int:
        self._f.seek(SUPERBLOCK_OFF_ROOT)
        data = self._f.read(8)
        if len(data) < 8:
            raise CorruptRecordError("Superblock root pointer missing")
        return struct.unpack("<Q", data)[0]

    def commit_root_address(self, root_address: int) -> None:
        self.lock()
        self._f.flush()
        if self._fsync:
            os.fsync(self._f.fileno())
        self._f.seek(SUPERBLOCK_OFF_ROOT)
        self._f.write(struct.pack("<Q", root_address))
        self._f.flush()
        if self._fsync:
            os.fsync(self._f.fileno())
        self.unlock()

    def write_record(self, payload: bytes) -> int:
        if not isinstance(payload, (bytes, bytearray, memoryview)):
            raise TypeError("payload must be bytes-like")
        payload = bytes(payload)
        checksum = zlib.crc32(payload)
        header = struct.pack(RECORD_HEADER_FORMAT, RECORD_MAGIC, len(payload), checksum)
        self._f.seek(0, os.SEEK_END)
        address = self._f.tell()
        self._f.write(header)
        self._f.write(payload)
        return address

    def read_record(self, address: int) -> bytes:
        if address == 0:
            raise CorruptRecordError("Address 0 is reserved")
        self._f.seek(address)
        header = self._f.read(RECORD_HEADER_SIZE)
        if len(header) < RECORD_HEADER_SIZE:
            raise CorruptRecordError("Record header is truncated")
        magic, length, checksum = struct.unpack(RECORD_HEADER_FORMAT, header)
        if magic != RECORD_MAGIC:
            raise CorruptRecordError("Record magic mismatch")
        payload = self._f.read(length)
        if len(payload) < length:
            raise CorruptRecordError("Record payload is truncated")
        if zlib.crc32(payload) != checksum:
            raise CorruptRecordError("Record checksum mismatch")
        return payload

    def stats(self) -> StorageStats:
        self._f.seek(0, os.SEEK_END)
        return StorageStats(file_size=self._f.tell())

    def close(self) -> None:
        self.unlock()
        self._f.close()
