# Architecture

PyFossil follows a layered architecture to keep durability, logic, and API concerns separate.

## Layers

1. API Layer
   - Public database interface with dict-like operations and optional transaction context.
   - Responsible for validating lifecycle, configuration, and high-level ergonomics.

2. Logical Layer (Engine)
   - Pluggable immutable data structures (starting with a binary search tree).
   - Exposes get/set/delete semantics and produces a root reference for commit.
   - Implements immutable updates by returning new root nodes.

3. Value/Serialization Layer
   - Encodes and decodes values using a serializer interface.
   - Defaults to raw bytes, with JSON and msgpack adapters as extensions.

4. Physical Storage Layer
   - Append-only record storage with a superblock pointing to the current root.
   - Atomic root update on sector boundary.
   - Checksums per record for corruption detection.
   - Crash recovery that scans for valid roots and rebuilds index state.

5. Maintenance Layer
   - Compaction to reclaim space and improve read locality.
   - Verification tools to validate checksums and internal structure.

6. Observability Layer
   - Exposes stats (tree depth, node count, fragmentation, file size, cache hit rate).
   - CLI for introspection and maintenance operations.

## Core Data Flow

- Writes append new records and produce a new logical root.
- Commit flushes records, then atomically updates the superblock root pointer.
- Reads traverse the immutable tree via references, loading nodes on demand.
- Crash recovery picks the most recent valid root and replays index state.

## Key Properties

- Atomicity: root update is a single atomic write.
- Durability: commit forces data to disk before root update.
- Isolation: baseline is no isolation; optional transaction layer adds MVCC or OCC.
- Consistency: no constraints at the engine level; left to user logic.
