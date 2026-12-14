# DocNova — mandatory agent instructions

## Before editing
1. Read this file, docs/CURRENT-STATUS.md, docs/AI-HANDOFF.md and docs/ROADMAP.md, in that order.
2. Confirm the actual checkout, branch, HEAD, working tree and fetch/push destinations. The sole intended remote is https://github.com/mjmadani07-dotcom/DocNova.git.
3. Read relevant architecture, decisions and tests; inspect actual source before trusting inherited descriptions.

## Boundaries
- Work only on DocNova. The original checkout at D:\DocForge-Codex\DocForge-Codex and the DocForge repository are reference-only.
- Preserve dirty work; do not reset hard, force-push, delete originals or overwrite user data. Keep existing predecessor documentation and attribution where applicable.
- Do not transfer secrets, API keys, credentials, real user documents, local settings, generated outputs, caches, virtual environments or other private runtime data into Git.
- Do not execute copied application until its settings paths, credential service IDs and other shared runtime locations have been inspected and isolated.
- Desktop-first and offline direct document conversion are working product constraints; do not introduce required servers, accounts or paid infrastructure without owner decision.

## Work cycle
Develop and test locally; make bounded changes; inspect diff; record exact test commands, results and limitations. Commit and push only to DocNova after checking remote and scope. Verify local/remote commit and tree parity. Initial documentation bootstrap is a special case; reconcile it with the local source without losing files or history. Prefer short-lived feature branches after the baseline and reviewed merges to main.

At each checkpoint update CURRENT-STATUS and AI-HANDOFF; update ROADMAP when scope or acceptance changes, DECISIONS for significant choices, and CHANGELOG for user-visible changes. Never mark a gate passed without evidence. Distinguish unit, integration, visual, Windows GUI and real provider acceptance. Do not treat previous chat memory as the source of truth.
