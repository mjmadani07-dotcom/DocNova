# Decisions

| ID | Date | Decision | Rationale / status |
|---|---|---|---|
| DN-001 | 2026-12-14 | Use independent name DocNova; no Codex in product name | Owner-approved separation from DocForge |
| DN-002 | 2026-12-14 | Use D:\Development\DocNova and private repository mjmadani07-dotcom/DocNova | Owner-approved independent local and remote development; original immutable |
| DN-003 | 2026-12-14 | Establish Phase 0 before feature development | Owner approved the roadmap/handoff approach; avoid confusing inherited claims with actual capability |
| DN-004 | 2026-12-14 | Keep roadmap, current status, AI handoff and AGENTS instructions versioned | Owner approved persistent documentation for independent AI sessions |
| DN-005 | 2026-12-14 | Preserve desktop-first/offline conversion and separate credentials | Initial inherited product constraint; validate and revisit only by explicit decision |
| DN-006 | 2026-12-14 | Bootstrap governance docs before source reconciliation if local access is blocked | Implementation decision; not proof of local synchronization or a source release |

Add entries rather than silently rewriting historical rationale. Mark proposed, accepted or superseded decisions explicitly.

| DN-007 | 2026-12-15 | Restore inherited specialized pack routing; use actual current 2.3 workflow, not generic authoring | Owner approved after D1T2 structural failure |
| DN-008 | 2026-12-15 | D1T3 is the cold-start acceptance case; canonical local workspace for new harness projects | Owner approved; actual runtime, source and QA evidence still required |


## Mandatory Master Template (2026-12-15)
Read [MASTER-TEMPLATE.md](MASTER-TEMPLATE.md) and [MASTER-TEMPLATE-v1.0.0.json](MASTER-TEMPLATE-v1.0.0.json). DN-COMPETENCY-MASTER v1.0.0 is the collection-wide mandatory contract: MT0 before authoring, MT1 before render, MT2 actual rendered visual/indices/style QA, MT3 verified delivery. Text-only identity page; no per-booklet redesign. Record template version, hashes and evidence in quality/MASTER-TEMPLATE-CONFORMANCE.json. Runtime enforcement, binary master and Windows sync remain unverified; do not claim automated or retroactive conformity.

| DN-009 | 2026-12-15 | Mandatory single versioned Master Template for competency booklets; prohibit identity table and per-booklet design | Owner directive; reference observed D1T3; runtime enforcement pending |

| DN-009 | 2026-12-15 | Mandatory single versioned Master Template for competency booklets; no identity table or per-booklet redesign | Owner directive; D1T3 observed layout baseline; executable integration pending |


2026-12-15 — Corrected master v1.0.1 supersedes v1.0.0: recovered original archived technical guide and engine/booklet_config.json verified against Starter. Restore B Lotus / Times New Roman and native typography/margins. Preview fallback is not final conformity. Original source baseline, Windows sync, binary master and executable gates remain unverified.


## 2026-12-15 — KB0/KB1 industrial context
Owner clarified that predominantly SPGC procedures are mandatory contextual evidence for general Iranian gas refinery training, not site-specific requirements. Prior D3T1 v2 lacked documented KB use. Read docs/KNOWLEDGE-BASE-GATE.md and overlay v1.1.0. Strict order: standards-only analysis, KB0, PD0 independent public web, draft, native production, KB1. Evidence coverage and actual use required; confidentiality and scope protected. Standalone tools/validate-kb-gate.mjs function passed 10 synthetic fixture tests (docs/KB-GATE-VALIDATION-RECEIPT.json); actual Node CLI/native integration, Windows sync and real booklet KB0/KB1 execution remain pending. Future engineering: wire into native prepare/candidate gates, bind exact catalog and artifact hashes, run positive and negative end-to-end regression. Do not mark previous outputs compliant automatically.
