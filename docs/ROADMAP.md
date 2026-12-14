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
