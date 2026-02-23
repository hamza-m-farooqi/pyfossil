import os

from pyfossil.storage import Storage


def test_storage_write_read_record(tmp_path):
    path = tmp_path / "db.dat"
    with open(path, "w+b") as f:
        storage = Storage(f)
        addr = storage.write_record(b"hello")
        assert storage.read_record(addr) == b"hello"


def test_superblock_root_persistence(tmp_path):
    path = tmp_path / "db.dat"
    with open(path, "w+b") as f:
        storage = Storage(f)
        assert storage.get_root_address() == 0
        storage.commit_root_address(123)
        assert storage.get_root_address() == 123

    with open(path, "r+b") as f:
        storage = Storage(f)
        assert storage.get_root_address() == 123


def test_storage_stats(tmp_path):
    path = tmp_path / "db.dat"
    with open(path, "w+b") as f:
        storage = Storage(f)
        storage.write_record(b"data")
        stats = storage.stats()
        assert stats.file_size > 0
