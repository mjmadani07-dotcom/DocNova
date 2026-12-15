# DocNova — independent roadmap

Updated 2026-12-14. Phase 0 is the only active phase; later milestones are proposed, not commitments. Do not assign inherited version numbers to DocNova without a release decision.

| Phase | Deliverable | Acceptance gate | Status |
|---|---|---|---|
| 0A | Independent repository and local baseline | Confirm paths and source copy, exclude unsafe/non-source files, initial source commit and parity | Partial |
| 0B | Runtime identity and isolation | Distinct application identity, settings, keyring, logs, cache and project/output defaults; original unaffected | Pending |
| 0C | Technical audit | Actual module/dependency inventory, license and provenance review, regression and Windows smoke results, reproducible setup | Pending |
| 0D | Baseline freeze | Updated docs, clean reviewed source, repeatable install/test/launch, tagged candidate with known limitations | Pending |
| 1 | Core document workflow | Verified local extraction, Markdown editing and reproducible Word conversion including bilingual examples | Planned |
| 2 | Editor and quality | RTL/LTR navigation, preview, safe save, structured quality findings and source fidelity checks | Planned |
| 3 | AI integration and long documents | Explicit network consent, secure credentials, cancellation and timeout, resumable generation, consistency review | Planned |
| 4 | Portable projects | Asset preservation, revisions, recovery and independent project round-trip | Planned |
| 5 | Windows release | Installer or documented distribution, real GUI/Word integration, regression and recovery acceptance | Planned |

## Immediate priorities
1. Reconcile repository documentation with the copied local source; preserve inherited docs as reference.
2. Audit source vs runtime artifacts and sensitive content; check license/provenance before publication.
3. Commit only intended source and documentation to the private DocNova remote; verify parity.
4. Audit and isolate settings directories, credential namespace, application identifiers, file associations and paths before launch.
5. Run existing tests, document real outcomes and determine the actual inherited capability baseline.
6. Set a first DocNova version only after the baseline is established.

## Change control
Keep a single active priority, define measurable acceptance for each work item and record decisions affecting scope. Update this roadmap whenever phase order or gates change. Inherited predecessor roadmap is reference material, not the current plan.

## P0 — inherited harness operational routing (2026-12-15)
Preserve `docs/HARNESS-ROADMAP-fa.md` as the inherited technical roadmap; verify its local existence and reconcile with DocNova baseline rather than resetting the product roadmap. The software isolation/source baseline remains incomplete. The owner additionally authorized a competency-training cold-start pilot D1T3. Apply SKILL-REGISTRY and BOOKLET-ACCEPTANCE before content generation. Documentation route, runtime pack detection, exact source intake, per-unit QA, candidate, global QA, Word render and independent fresh-chat test are separate gates. No acceptance based on an externally generated Word preview. Generalize industry examples; no South Pars-specific scenarios.

## Independent archived Harness execution (2026-12-15)
A supported standalone workspace can be reconstructed from the owner's Library archives DocForge-Codex-Starter.zip, DocForge-Codex-Update-2.2.zip and DocForge-Codex-Update-2.3.zip. Extract to a NEW isolated workspace, read patch instructions, apply updates in order with their original hash-checking updater, no overrides. Do not edit original DocForge or Windows checkout. Verify pack version with python -m docforge.harness_cli packs; read actual Quality Gates 2.3, 2.2, CODEX-WORKFLOW, pack and references. Pin inputs at DocNova-Content commit; use the supported native GitHub connector to inspect authorized documents and verify hashes. Keep source disposition including all KB records; do not import unapproved organizational text. Exact D1T2 plan and allocation validated by real archived engine (8 units, 40 requirements), negative control rejected, 24 targeted tests reported passed; broad regression not completed. See [validation receipt](https://github.com/mjmadani07-dotcom/DocNova-Content/blob/main/booklets/D1T2/planning/HARNESS-ARCHIVE-VALIDATION.json) and content project PROGRESS. Independent archived execution is not proof of live Windows parity, transport, installer or current runtime integration. It is not a substitute for preflight, unit reviews, global QA or human approval. Preserve explicit stage evidence and actual engine output. Do not retry or circumvent a blocked host operation. Prior interface 0.2.0 remains an unintegrated candidate.


## Mandatory Master Template (2026-12-15)
Read [MASTER-TEMPLATE.md](MASTER-TEMPLATE.md) and [MASTER-TEMPLATE-v1.0.1.json](MASTER-TEMPLATE-v1.0.1.json). DN-COMPETENCY-MASTER v1.0.1 is the collection-wide mandatory contract: MT0 before authoring, MT1 before render, MT2 actual rendered visual/indices/style QA, MT3 verified delivery. Text-only identity page; no per-booklet redesign. Record template version, hashes and evidence in quality/MASTER-TEMPLATE-CONFORMANCE.json. Runtime enforcement, binary master and Windows sync remain unverified; do not claim automated or retroactive conformity.

Next engineering milestone: create a clean reusable Word master with verified hash, implement profile resolution and MT conformance validation in the actual renderer/CLI, positive/negative regression tests and independent cold-start acceptance; migrate prior outputs only by versioned revisions.


## Master Template — 2026-12-15
The mandatory collection-wide DN-COMPETENCY-MASTER v1.0.1 contract and MT0–MT3 are documented in docs/MASTER-TEMPLATE.md and docs/MASTER-TEMPLATE-v1.0.1.json. Read before booklet work. Next engineering milestone: clean reusable binary master, native profile resolution and conformance checks, negative controls (identity table, style drift, stale version, appendix mismatch, index errors), two distinct positive booklets and independent cold start. No runtime enforcement, local sync or retroactive conformity claimed.


2026-12-15 — Corrected master v1.0.1 supersedes v1.0.0: recovered original archived technical guide and engine/booklet_config.json verified against Starter. Restore B Lotus / Times New Roman and native typography/margins. Preview fallback is not final conformity. Original source baseline, Windows sync, binary master and executable gates remain unverified.


## 2026-12-15 — KB0/KB1 industrial context
Owner clarified that predominantly SPGC procedures are mandatory contextual evidence for general Iranian gas refinery training, not site-specific requirements. Prior D3T1 v2 lacked documented KB use. Read docs/KNOWLEDGE-BASE-GATE.md and overlay v1.1.0. Strict order: standards-only analysis, KB0, PD0 independent public web, draft, native production, KB1. Evidence coverage and actual use required; confidentiality and scope protected. Standalone tools/validate-kb-gate.mjs function passed 10 synthetic fixture tests (docs/KB-GATE-VALIDATION-RECEIPT.json); actual Node CLI/native integration, Windows sync and real booklet KB0/KB1 execution remain pending. Future engineering: wire into native prepare/candidate gates, bind exact catalog and artifact hashes, run positive and negative end-to-end regression. Do not mark previous outputs compliant automatically.
