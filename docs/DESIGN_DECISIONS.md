# Design Decisions

## 1. Append-Only Storage
- Decision: all writes append; no in-place updates.
- Rationale: simpler crash safety, immutable data, easy recovery.
- Tradeoff: disk growth; requires compaction.

## 2. Atomic Root Pointer
- Decision: superblock contains a root address; update is atomic.
- Rationale: guarantees readers see either old or new state, never partial.
- Tradeoff: limited metadata stored here; must keep it small and aligned.

## 3. Immutable Logical Structures
- Decision: logical trees return new roots on writes.
- Rationale: enables snapshot reads and simplifies concurrency.
- Tradeoff: more nodes written per update; mitigated by structural sharing.

## 4. Pluggable Engines
- Decision: engine interface abstracts tree implementation.
- Rationale: supports BST, AVL, B+ tree, or LSM variants.
- Tradeoff: additional abstraction and testing complexity.

## 5. Serializer Abstraction
- Decision: serializer interface with default bytes behavior.
- Rationale: accommodates JSON/msgpack/custom without touching storage logic.
- Tradeoff: performance depends on serializer choice.

## 6. Explicit Fsync Policy
- Decision: expose durability modes (always, periodic, manual).
- Rationale: allow performance vs durability tuning by user.
- Tradeoff: users must understand durability implications.

## 7. Crash Recovery via Root Scanning
- Decision: store multiple generations of root pointers.
- Rationale: provides recovery from partial writes or corruption.
- Tradeoff: slightly more complex superblock management.

## 8. Observability First
- Decision: include stats and verification in v1.
- Rationale: makes the system inspectable and educational.
- Tradeoff: added API surface and maintenance cost.
