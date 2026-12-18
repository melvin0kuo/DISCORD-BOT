# DCBot reliability

1. Add a separate SQLite store for explicit owner-confirmed, channel-scoped facts. /memory set/list/forget, optional same-channel source and confirmed selective chat scope clear. Verify correction, privacy, forgotten data and unrelated scopes.
2. Gate legacy semantic recalls by cosine similarity. Never save model answers as new semantic memories. Clear persisted and active conversation caches with explicit user confirmation, without touching Discord messages or unrelated profiles.
3. Bypass duplicate completion preflight for small text with conservative byte headroom; use exact path for large/image. Verify token-budget regressions.
4. Integrate attachment provenance and progress/cancel work. Run complete offline tests in worktree; deploy only touched source files with rollback and verify the existing Discord connection.
