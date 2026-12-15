# Testing and evidence

No DocNova test run is confirmed at bootstrap. Existing predecessor tests are candidates only.

## Baseline checks
- Verify copied-file evidence, Git root, sole intended remote, reviewed tracked files and local/remote commit equality.
- Inspect dependencies and launch scripts; use isolated environment and disposable settings.
- Ensure no write occurs to original project or its settings/credential namespace.

## Test matrix
| Level | Required scenarios |
|---|---|
| Unit | Parsers, path resolution, configuration, validation, API adapters with mocked responses |
| Integration | Markdown-to-DOCX, extraction from representative synthetic Word/PDF/XLSX, assets, equations, tables |
| Desktop Windows | Launch, RTL/LTR editing, template changes, save/export, cancellation, failure recovery |
| Isolation | Run predecessor and DocNova against separate test profiles; compare source and original mutable data before/after |
| Security/privacy | No credential exposure, safe paths, explicit AI consent, network failure and malformed responses |
| Portability | Clean setup on another machine or isolated directory, documented dependencies and repeatable outputs |

## Candidate commands
After confirming actual layout and dependencies, create an isolated Python environment and run the repository's existing test entry point (the predecessor documents `python -m unittest discover -s tests -v`). Do not run inherited scripts blindly. Check Pandoc and optional Word/OCR prerequisites. Do not claim these commands have been executed.

## Evidence format
Record date, OS/tool versions, commit SHA, exact command, exit code, test counts, failing/skipped cases and evidence location. Separate structural validation from visual Word review, actual Windows GUI and live AI acceptance.

## Cold-start booklet test
Use [BOOKLET-ACCEPTANCE.md](BOOKLET-ACCEPTANCE.md). Test the actual registry and gates in the local harness, not a generic externally generated document. Negative tests use synthetic fixtures only: missing required knowledge, unsupported claim, missing independent exercise, more than two guided exercises, missing evidence, unresolved QA and stale hash must not be accepted. Use the existing tests and documented entry points; record actual results. Real D1T3 remains a separate production acceptance and requires a genuine new conversation for the no-memory claim.

## Visual QA tests (required, not yet executed)
Follow [VISUAL-QUALITY-GATE.md](VISUAL-QUALITY-GATE.md). Use synthetic negative controls: omitted source image with no disposition, missing asset, duplicate figure ID, missing source, erroneous decision branch, illegible reduced figure, aspect distortion, wrong anchor, split caption, stale list-of-figures page, missing rendered-page inspection or stale hash. Each must block final acceptance; record actual test/evidence separately from governance changes. Full human-scale inspection of actual candidate pages remains required even if automated checks pass.


## Mandatory Master Template (2026-12-15)
Read [MASTER-TEMPLATE.md](MASTER-TEMPLATE.md) and [MASTER-TEMPLATE-v1.0.1.json](MASTER-TEMPLATE-v1.0.1.json). DN-COMPETENCY-MASTER v1.0.1 is the collection-wide mandatory contract: MT0 before authoring, MT1 before render, MT2 actual rendered visual/indices/style QA, MT3 verified delivery. Text-only identity page; no per-booklet redesign. Record template version, hashes and evidence in quality/MASTER-TEMPLATE-CONFORMANCE.json. Runtime enforcement, binary master and Windows sync remain unverified; do not claim automated or retroactive conformity.


## Master Template — 2026-12-15
The mandatory collection-wide DN-COMPETENCY-MASTER v1.0.1 contract and MT0–MT3 are documented in docs/MASTER-TEMPLATE.md and docs/MASTER-TEMPLATE-v1.0.1.json. Read before booklet work. Next engineering milestone: clean reusable binary master, native profile resolution and conformance checks, negative controls (identity table, style drift, stale version, appendix mismatch, index errors), two distinct positive booklets and independent cold start. No runtime enforcement, local sync or retroactive conformity claimed.


2026-12-15 — Corrected master v1.0.1 supersedes v1.0.0: recovered original archived technical guide and engine/booklet_config.json verified against Starter. Restore B Lotus / Times New Roman and native typography/margins. Preview fallback is not final conformity. Original source baseline, Windows sync, binary master and executable gates remain unverified.


## 2026-12-15 — KB0/KB1 industrial context
Owner clarified that predominantly SPGC procedures are mandatory contextual evidence for general Iranian gas refinery training, not site-specific requirements. Prior D3T1 v2 lacked documented KB use. Read docs/KNOWLEDGE-BASE-GATE.md and overlay v1.1.0. Strict order: standards-only analysis, KB0, PD0 independent public web, draft, native production, KB1. Evidence coverage and actual use required; confidentiality and scope protected. Standalone tools/validate-kb-gate.mjs function passed 10 synthetic fixture tests (docs/KB-GATE-VALIDATION-RECEIPT.json); actual Node CLI/native integration, Windows sync and real booklet KB0/KB1 execution remain pending. Future engineering: wire into native prepare/candidate gates, bind exact catalog and artifact hashes, run positive and negative end-to-end regression. Do not mark previous outputs compliant automatically.
