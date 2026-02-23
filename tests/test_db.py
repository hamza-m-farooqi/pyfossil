import os

import pytest

from pyfossil import JSONSerializer, connect
from pyfossil.errors import KeyNotFoundError


def test_set_get_commit(tmp_path):
    path = tmp_path / "db.dat"
    db = connect(str(path))
    db[b"k1"] = b"v1"
    db.commit()
    db.close()

    db2 = connect(str(path))
    assert db2[b"k1"] == b"v1"
    db2.close()


def test_delete(tmp_path):
    path = tmp_path / "db.dat"
    db = connect(str(path))
    db[b"k1"] = b"v1"
    db.commit()
    del db[b"k1"]
    db.commit()
    db.close()

    db2 = connect(str(path))
    with pytest.raises(KeyNotFoundError):
        _ = db2[b"k1"]
    db2.close()


def test_uncommitted_changes_not_persisted(tmp_path):
    path = tmp_path / "db.dat"
    db = connect(str(path))
    db[b"k1"] = b"v1"
    db.commit()
    db[b"k1"] = b"v2"
    db.close()

    db2 = connect(str(path))
    assert db2[b"k1"] == b"v1"
    db2.close()


def test_json_serializer(tmp_path):
    path = tmp_path / "db.dat"
    db = connect(str(path), serializer=JSONSerializer())
    db["user"] = {"id": 1, "name": "Ada"}
    db.commit()
    db.close()

    db2 = connect(str(path), serializer=JSONSerializer())
    assert db2["user"]["name"] == "Ada"
    db2.close()
