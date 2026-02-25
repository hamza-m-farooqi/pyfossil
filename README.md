# PyFossil

PyFossil is a lightweight, immutable embedded key/value database for Python.

## Features

- Append-only storage with atomic commits
- Immutable binary search tree engine
- Crash recovery via root scanning
- Record checksums and verification
- Manual compaction
- CLI tools for stats/verify/compact

## Quick Start

```python
from pyfossil import connect

db = connect("data.db")
db[b"hello"] = b"world"
db.commit()
print(db[b"hello"])
```

## CLI

```bash
pyfossil data.db stats
pyfossil data.db verify
pyfossil data.db compact
```

## Status

This project is under active development. See `docs/PHASES/PHASE_2.md` for the current checklist.
