# Philosophy

1. Make correctness the default.
   - Atomic commits and crash recovery are non-negotiable.

2. Prefer immutability.
   - Immutable structures reduce edge cases and simplify concurrency.

3. Separate concerns.
   - Physical storage, logical structures, and public API must be cleanly decoupled.

4. Be explicit with performance tradeoffs.
   - Provide knobs (fsync policy, compaction, caching) and document the impact.

5. Teach by example.
   - The codebase should be readable, with docs that explain why decisions were made.

6. Grow by capability, not by complexity.
   - Each new feature should deliver a clear user-visible benefit.
