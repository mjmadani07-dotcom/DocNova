# Production boundaries

DocNova owns the local CLI, validators, skills and renderer. DocNova-Content owns original inputs, the shared evidence collection, private review evidence and Word artifacts. Keep the checkouts separate. Preserve the original DocForge sources and attribution. The native engine is derived from the owner-supplied DocForge-Codex Starter and updates 2.2 and 2.3.

docnova.intake binds ordered inputs to content hashes. docforge composes scoped evidence and unit reviews. codex_candidate verifies assembly. docnova.delivery checks the native Word and rendered proof. Receipts detect accidental changes. They are local records, not authenticated reviewer signatures or proof of scientific validity. The engine does not make model calls. Authorized agents supply research and reviews.

For a collection change, verify original files, provenance, current versions, unit mappings and exceptions in the private repository. Update docnova/collection.json only after independent review. Recheck inventory and tests. Never auto-trust regenerated hashes.
