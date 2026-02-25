import os
import struct
import zlib
from dataclasses import dataclass
from typing import BinaryIO

import portalocker

from .errors import CorruptRecordError

SUPERBLOCK_SIZE = 4096
SUPERBLOCK_MAGIC = b"PYFOSSIL"
SUPERBLOCK_VERSION = 2
SUPERBLOCK_HEADER_FORMAT = "<8sIIII"
SUPERBLOCK_HEADER_SIZE = struct.calcsize(SUPERBLOCK_HEADER_FORMAT)

ROOT_ENTRY_FORMAT = "<QI"
ROOT_ENTRY_SIZE = struct.calcsize(ROOT_ENTRY_FORMAT) + 4

RECORD_MAGIC = b"PFDB"
RECORD_HEADER_FORMAT = "<4sII"
RECORD_HEADER_SIZE = struct.calcsize(RECORD_HEADER_FORMAT)


@dataclass
class StorageStats:
    file_size: int
    root_entries: int


class Storage:
    def __init__(self, file: BinaryIO, fsync: bool = True):
        self._f = file
        self._fsync = fsync
        self.locked = False
        self._root_capacity = (SUPERBLOCK_SIZE - SUPERBLOCK_HEADER_SIZE) // ROOT_ENTRY_SIZE
        self._root_index = 0
        self._ensure_superblock()

    @property
    def closed(self) -> bool:
        return self._f.closed

    @property
    def fsync(self) -> bool:
        return self._fsync

    @property
    def root_index(self) -> int:
        return self._root_index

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
            data = self._f.read(SUPERBLOCK_HEADER_SIZE)
            if len(data) < SUPERBLOCK_HEADER_SIZE:
                raise CorruptRecordError("Superblock is truncated")
            magic, version, root_index, root_capacity, _reserved = struct.unpack(
                SUPERBLOCK_HEADER_FORMAT, data
            )
            if magic != SUPERBLOCK_MAGIC or version != SUPERBLOCK_VERSION:
                raise CorruptRecordError("Superblock is invalid")
            if root_capacity != self._root_capacity:
                raise CorruptRecordError("Superblock capacity mismatch")
            if size < SUPERBLOCK_SIZE:
                raise CorruptRecordError("Superblock size is invalid")
            self._root_index = root_index

    def _write_superblock(self, root_address: int) -> None:
        self._f.seek(0)
        header = struct.pack(
            SUPERBLOCK_HEADER_FORMAT,
            SUPERBLOCK_MAGIC,
            SUPERBLOCK_VERSION,
            self._root_index,
            self._root_capacity,
            0,
        )
        self._f.write(header)
        entries = b"\x00" * (SUPERBLOCK_SIZE - SUPERBLOCK_HEADER_SIZE)
        self._f.write(entries)
        self._f.flush()
        if self._fsync:
            os.fsync(self._f.fileno())
        if root_address != 0:
            self.commit_root_address(root_address)

    def get_root_address(self) -> int:
        entries = self._read_root_entries()
        if not entries:
            return 0
        for offset in range(self._root_capacity):
            idx = (self._root_index - 1 - offset) % self._root_capacity
            address, checksum = entries[idx]
            if address == 0 and checksum == 0:
                continue
            if checksum == self._root_checksum(address):
                return address
        return 0

    def commit_root_address(self, root_address: int) -> None:
        self.lock()
        self._f.flush()
        if self._fsync:
            os.fsync(self._f.fileno())
        entry_offset = self._root_entry_offset(self._root_index)
        self._f.seek(entry_offset)
        checksum = self._root_checksum(root_address)
        entry = struct.pack(ROOT_ENTRY_FORMAT, root_address, checksum) + b"\x00" * 4
        self._f.write(entry)
        self._root_index = (self._root_index + 1) % self._root_capacity
        self._f.seek(0)
        header = struct.pack(
            SUPERBLOCK_HEADER_FORMAT,
            SUPERBLOCK_MAGIC,
            SUPERBLOCK_VERSION,
            self._root_index,
            self._root_capacity,
            0,
        )
        self._f.write(header)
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
        return StorageStats(file_size=self._f.tell(), root_entries=self._root_capacity)

    def close(self) -> None:
        self.unlock()
        self._f.close()

    def verify_records(self) -> dict:
        ok = 0
        bad = 0
        truncated = 0
        self._f.seek(0, os.SEEK_END)
        end = self._f.tell()
        pos = SUPERBLOCK_SIZE
        while pos < end:
            self._f.seek(pos)
            header = self._f.read(RECORD_HEADER_SIZE)
            if len(header) < RECORD_HEADER_SIZE:
                truncated += 1
                break
            magic, length, checksum = struct.unpack(RECORD_HEADER_FORMAT, header)
            if magic != RECORD_MAGIC:
                bad += 1
                break
            payload = self._f.read(length)
            if len(payload) < length:
                truncated += 1
                break
            if zlib.crc32(payload) != checksum:
                bad += 1
                break
            ok += 1
            pos += RECORD_HEADER_SIZE + length
        return {"ok": ok, "bad": bad, "truncated": truncated}

    def _root_entry_offset(self, index: int) -> int:
        return SUPERBLOCK_HEADER_SIZE + (index * ROOT_ENTRY_SIZE)

    def _read_root_entries(self) -> list[tuple[int, int]]:
        entries = []
        self._f.seek(SUPERBLOCK_HEADER_SIZE)
        for _ in range(self._root_capacity):
            raw = self._f.read(ROOT_ENTRY_SIZE)
            if len(raw) < ROOT_ENTRY_SIZE:
                break
            root_address, checksum = struct.unpack(ROOT_ENTRY_FORMAT, raw[:12])
            entries.append((root_address, checksum))
        return entries

    @staticmethod
    def _root_checksum(root_address: int) -> int:
        return zlib.crc32(struct.pack("<Q", root_address))
