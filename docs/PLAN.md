# Plan

## Milestones

1. Core MVP
- Storage layer with append-only records
- Superblock root pointer and atomic commit
- Immutable binary search tree engine
- Serializer interface with bytes and JSON
- Basic API: open/get/set/delete/commit/close
- Initial tests for crash safety and persistence

2. Reliability & Maintenance
- Crash recovery via root scanning
- Checksums and corruption detection
- Compaction mechanism
- Verification and stats

3. Extensibility
- Additional engine (AVL or B+ tree)
- Transaction API (optimistic or MVCC)
- Snapshot reads

4. Productization
- CLI tooling
- Documentation polish
- Benchmarks and charts
- PyPI packaging and release

## Deliverables
- Clean public API and reference docs
- Robust storage invariants
- Test suite covering durability and recovery
- Examples and sample apps
