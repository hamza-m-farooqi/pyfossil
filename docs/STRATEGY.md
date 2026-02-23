# Strategy

## Product Strategy
- Deliver a focused embedded KV store with strong crash safety and clean ergonomics.
- Provide a minimal but polished API that is stable for v1.
- Position as "SQLite-like embedded KV for Python" with immutable internals.

## Engineering Strategy
- Build the minimal correct core first (storage + immutable BST + commit).
- Add compaction and recovery before performance tuning.
- Maintain high test coverage for durability and crash scenarios.
- Keep each layer independently testable with interfaces.

## Documentation Strategy
- Explain "why" as much as "how".
- Provide architecture docs, decisions, and a learning path.
- Include benchmarks and charts in README.

## Release Strategy
- v0.1: stable API + crash-safe core + tests.
- v0.2: compaction + stats/verify CLI.
- v0.3: alternative tree engine (AVL or B+).
- v1.0: solid docs, benchmarks, and stable API guarantees.
