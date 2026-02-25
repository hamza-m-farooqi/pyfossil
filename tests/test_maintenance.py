import os

import pytest

from pyfossil import connect
from pyfossil.storage import (
    RECORD_HEADER_SIZE,
    SUPERBLOCK_HEADER_SIZE,
    SUPERBLOCK_SIZE,
    ROOT_ENTRY_SIZE,
    Storage,
)


def test_root_recovery_uses_previous_valid_entry(tmp_path):
    path = tmp_path / "db.dat"
    db = connect(str(path))
    db[b"k1"] = b"v1"
    db.commit()
    db[b"k1"] = b"v2"
    db.commit()
    db.close()

    with open(path, "r+b") as f:
        storage = Storage(f)
        latest_index = (storage.root_index - 1) % storage._root_capacity
        entry_offset = SUPERBLOCK_HEADER_SIZE + (latest_index * ROOT_ENTRY_SIZE)
        f.seek(entry_offset + 8)
        f.write(b"\x00\x00\x00\x00")

    db2 = connect(str(path))
    assert db2[b"k1"] == b"v1"
    db2.close()


def test_compaction_reduces_file_and_preserves_data(tmp_path):
    path = tmp_path / "db.dat"
    db = connect(str(path))
    for i in range(100):
        db[f"k{i}".encode()] = f"v{i}".encode()
    db.commit()
    for i in range(0, 100, 2):
        del db[f"k{i}".encode()]
    db.commit()
    before = db.stats()["file_size"]
    db.compact()
    after = db.stats()["file_size"]
    assert after < before
    assert db[b"k1"] == b"v1"
    with pytest.raises(KeyError):
        _ = db[b"k2"]
    db.close()


def test_verify_detects_corruption(tmp_path):
    path = tmp_path / "db.dat"
    db = connect(str(path))
    db[b"k1"] = b"v1"
    db.commit()
    db.close()

    with open(path, "r+b") as f:
        f.seek(SUPERBLOCK_SIZE + RECORD_HEADER_SIZE)
        byte = f.read(1)
        f.seek(SUPERBLOCK_SIZE + RECORD_HEADER_SIZE)
        f.write(bytes([byte[0] ^ 0xFF]))

    db2 = connect(str(path))
    result = db2.verify()
    assert result["bad"] == 1
    db2.close()
