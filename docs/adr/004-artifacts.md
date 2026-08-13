# ADR 004: Metadata-backed local artifacts
Artifacts use UUID storage keys plus database lifecycle metadata instead of user paths. This prevents traversal and makes a future object-store transition straightforward, accepting that a scheduled cleanup worker remains necessary.
