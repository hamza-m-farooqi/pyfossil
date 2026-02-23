# PyFossil

PyFossil is a lightweight, immutable embedded key/value database for Python.

## Quick Start

```python
from pyfossil import connect

db = connect("data.db")
db[b"hello"] = b"world"
db.commit()
print(db[b"hello"])
```

## Status

This project is under active development. See `docs/PHASES/PHASE_1.md` for the current checklist.
