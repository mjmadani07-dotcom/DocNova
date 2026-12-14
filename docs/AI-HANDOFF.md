# AI handoff — DocNova

Updated 2026-12-14. This is the continuation guide, not an execution receipt.

## Start of every session
Read AGENTS.md, CURRENT-STATUS.md, this file, ROADMAP.md and DECISIONS.md. Confirm device, checkout, branch, working tree and remote before writes. Treat the current repository and actual source as authoritative over conversation memory.

## Project identity
- Product: DocNova.
- Local root: D:\Development\DocNova.
- Private GitHub: https://github.com/mjmadani07-dotcom/DocNova.
- Original: D:\DocForge-Codex\DocForge-Codex and GitHub DocForge; reference-only, never a write target.

## Handoff checkpoint
The local copy and separate Git initialization were reported complete in the prior Bridge checkpoint, but the source has not been reconciled with GitHub. The first repository documentation commit(s) are a governance bootstrap, not a source release. No code changes or runtime acceptance are represented by these docs.

## Ordered continuation
1. Read current remote HEAD and local HEAD/index/status; check that all Git fetch/push destinations are DocNova.
2. Compare docs and preserve predecessor material before replacing active guidance; do not lose copied files.
3. Audit versionable source vs ignored/generated/runtime files, including workflows and large files; inspect licensing/attribution and secret handling. Do not expose private content in logs.
4. Reconcile initial documentation and local source in one normal Git history. Never force-push or silently overwrite files.
5. Audit app identity, local settings, keyring identifiers, logs, cache, temp and output paths. Isolate them; run acceptance tests before claiming independence.
6. Run reproducible local tests; document results, gaps and actual next work.

## Completion notes required
Record affected files, commit SHA, remote verification, tests/exit codes, risks, pending work, decisions and the next smallest executable task. Update current status and this file in the same logical change. If the Bridge is unavailable, clearly distinguish remote-only changes and local pending sync. Do not claim background completion.
