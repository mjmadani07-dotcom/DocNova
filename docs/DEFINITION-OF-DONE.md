# Definition of done

## Phase 0 baseline
- [ ] Local source and remote history reconciled; no source loss.
- [ ] Only reviewed source/docs/assets under version control; no secrets or private runtime data.
- [ ] Original project untouched and no shared mutable runtime state.
- [ ] License/provenance and dependencies documented.
- [ ] Clean setup instructions and actual Windows launch/test evidence.
- [ ] Roadmap, status, handoff and architecture consistent with observed source.
- [ ] Git commit and remote parity verified; baseline version/tag agreed.

## Every development task
A task is done only when scope and acceptance criteria are met, changes are confined to DocNova, existing work is preserved, applicable tests actually pass or gaps are explicitly reported, and the reviewed local commit is synchronized to the intended remote. Update status/handoff and relevant decision/changelog entries.

## Release
A release additionally requires verified distribution/setup, bilingual representative documents, visual export review, documented privacy and limitations, recovery tests and owner acceptance. A successful commit, workflow or generated file is not by itself a release.

## Booklet task acceptance
All applicable gates in BOOKLET-ACCEPTANCE must have actual evidence. A candidate needing expert review may be labeled as such only. A failed or blocked stage cannot be declared complete; no generic substitute for pack selection, unit review, global QA or shared renderer. Fresh-chat reproducibility must be demonstrated separately.

## Visual acceptance for every booklet
All VQ0/VQ1/VQ2 requirements in [VISUAL-QUALITY-GATE.md](VISUAL-QUALITY-GATE.md) must have actual evidence, reconciled original/selected/embedded/omitted figures, updated indices and full page inspection bound to the delivered Word hash. Missing evidence blocks final acceptance; a review preview is not completion.


## Mandatory Master Template (2026-12-15)
Read [MASTER-TEMPLATE.md](MASTER-TEMPLATE.md) and [MASTER-TEMPLATE-v1.0.1.json](MASTER-TEMPLATE-v1.0.1.json). DN-COMPETENCY-MASTER v1.0.1 is the collection-wide mandatory contract: MT0 before authoring, MT1 before render, MT2 actual rendered visual/indices/style QA, MT3 verified delivery. Text-only identity page; no per-booklet redesign. Record template version, hashes and evidence in quality/MASTER-TEMPLATE-CONFORMANCE.json. Runtime enforcement, binary master and Windows sync remain unverified; do not claim automated or retroactive conformity.


## Mandatory Master Template (2026-12-15)
Read [MASTER-TEMPLATE.md](MASTER-TEMPLATE.md) and [MASTER-TEMPLATE-v1.0.1.json](MASTER-TEMPLATE-v1.0.1.json). DN-COMPETENCY-MASTER v1.0.1 is mandatory for every competency booklet: MT0 before authoring, MT1 before render, MT2 actual rendered style/indices/visual QA, MT3 verified delivery. Text-only identity page, no per-booklet redesign. Record template version, hashes and evidence in quality/MASTER-TEMPLATE-CONFORMANCE.json. Missing evidence blocks final acceptance. These documented gates supplement native gates; automated enforcement, binary master and Windows sync are pending.

Use original B Lotus/Times New Roman target profile; v1.0.0 is superseded. Substitution permits a labelled preview only, not final visual acceptance.
