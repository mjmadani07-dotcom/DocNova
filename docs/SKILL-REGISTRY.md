# Skill registry — local DocNova packs

Registry derived from the actual local plugin inventory on 2026-12-14/15 (Bridge run 49407363016). Root: plugins/docforge/skills/. Recheck on each use; this registry is routing guidance, not a replacement for local SKILL.md, pack.json or runtime pack discovery.

| Skill | Trigger | Required entry | Observed status |
|---|---|---|---|
| competency-training | Professional competency training booklet / کتابچه آموزشی صلاحیت حرفه‌ای | competency-training/pack.json and SKILL.md; root QUALITY-GATES-2.3-fa.md first | Pack v2.3, adapter competency, renderer competency_training; runtime acceptance pending |
| docforge-markdown | Shared Markdown authoring and Word conversion | docforge-markdown/SKILL.md, references/Markdown_Generation_Guideline.md, references/conversion-tool.md, references/document_config.json | Shared skill; real conversion and profile must be verified |
| engineering-report | Technical/engineering reports | engineering-report/pack.json, SKILL.md, references/policy.md; shared Markdown skill | Inherited initial pack; no DocNova acceptance claimed |
| standard-operating-procedure | SOP / operational procedure | standard-operating-procedure/pack.json, SKILL.md, references/policy.md; shared Markdown skill | Inherited initial pack; no DocNova acceptance claimed |

Plugin root plugin.json + README.md and evaluations/acceptance.md describe an experimental local package. It is not necessarily an installed/registered ChatGPT plugin. Use the local CLI or an authorized executor, not invented tool names.

## Competency-training reference order
Root QUALITY-GATES-2.3-fa.md overrides earlier conflicting rules; root QUALITY-GATES-2.2-fa.md and matching references/quality-gates-v2.2.md and v2.3.md; CODEX-WORKFLOW.md; skill and references/production-policy.md; production-v2.1/Booklet-Template-v1.1.md, DACUM-SCID-Learning-Guide-Production-Standard-v2.1.md, Editorial-Style-Guide-v1.1.md, Markdown-Booklet-Technical-Guide-v1.1.md, Implementation-Roadmap-v2.1.md, Pilot-Chapter-Map.md. Follow actual pack manifest and source precedence. Shared Markdown contract is required but cannot override specific booklet architecture. Committee-approved structure is one Step per chapter, one Knowledge per subchapter, theory/technical content, examples, one or two guided exercises, independent exercise; chapter intro/summary and front/back matter according to the current template.

Never fall back to 1.1 production standard because 2.3 files are inaccessible. Record missing file and block production stage.

Evidence: https://github.com/mjmadani07-dotcom/Local-System-Bridge/actions/runs/49407363016.

## Mandatory DocNova visual governance overlay
Read [VISUAL-QUALITY-GATE.md](VISUAL-QUALITY-GATE.md) with the current 2.3 references. This adds required visual intake, semantic verification and render evidence; it never replaces native quality gates or their precedence.


## Mandatory Master Template (2026-12-15)
Read [MASTER-TEMPLATE.md](MASTER-TEMPLATE.md) and [MASTER-TEMPLATE-v1.0.1.json](MASTER-TEMPLATE-v1.0.1.json). DN-COMPETENCY-MASTER v1.0.1 is the collection-wide mandatory contract: MT0 before authoring, MT1 before render, MT2 actual rendered visual/indices/style QA, MT3 verified delivery. Text-only identity page; no per-booklet redesign. Record template version, hashes and evidence in quality/MASTER-TEMPLATE-CONFORMANCE.json. Runtime enforcement, binary master and Windows sync remain unverified; do not claim automated or retroactive conformity.


## Mandatory Master Template (2026-12-15)
Read [MASTER-TEMPLATE.md](MASTER-TEMPLATE.md) and [MASTER-TEMPLATE-v1.0.1.json](MASTER-TEMPLATE-v1.0.1.json). DN-COMPETENCY-MASTER v1.0.1 is mandatory for every competency booklet: MT0 before authoring, MT1 before render, MT2 actual rendered style/indices/visual QA, MT3 verified delivery. Text-only identity page, no per-booklet redesign. Record template version, hashes and evidence in quality/MASTER-TEMPLATE-CONFORMANCE.json. Missing evidence blocks final acceptance. These documented gates supplement native gates; automated enforcement, binary master and Windows sync are pending.

Use original B Lotus/Times New Roman target profile; v1.0.0 is superseded. Substitution permits a labelled preview only, not final visual acceptance.


## Mandatory pre-draft independent research and Master Template — 2026-12-15
Before authoring any competency booklet, apply the native 2.3/2.2 gates plus [the agent overlay](https://github.com/mjmadani07-dotcom/DocNova/blob/main/docs/HARNESS-AGENT-OVERLAY.md). Resolve current Master Template 1.0.1 (B Lotus / Times New Roman; actual engine/booklet_config.json); alternate fonts are preview only. First inspect actual standards independently, then perform preliminary independent public web research from non-confidential queries before opening/using the author draft. Record the search/excerpts/source applicability, then audit the draft against this evidence and complete per-unit research. Do not accept draft as scientific authority. When web access is absent or blocked, record it; authorized offline independent technical sources may support a clearly limited review, but unverified current legal/technical claims cannot pass. Native lexical retrieval is not a web search and does not establish research chronology or current source validity. Do not claim new executable enforcement merely from this policy.


## Mandatory KB0 — Iranian refinery context (owner directive 2026-12-15)
Read [KNOWLEDGE-BASE-GATE.md](https://github.com/mjmadani07-dotcom/DocNova/blob/main/docs/KNOWLEDGE-BASE-GATE.md). After independent CS/AS analysis and before PD0/draft access, complete KB0 using actual authorized, relevant knowledge-base contents, predominantly South Pars Gas Complex procedures as Iranian industrial context, NOT universal SPGC requirements. Persist catalog snapshot, document-level dispositions, content locators, per-unit context mapping and generalization decisions in planning/KB0-CONTEXT.json and planning/INDUSTRIAL-CONTEXT.md; bind authorized evidence to native SOURCE-DISPOSITION and RESEARCH-PLAN. Do not silently skip the KB, infer content from filenames, or substitute general web research. If evidence/access is insufficient, KB0 BLOCKED; no draft opening or new authoring until resolved or explicit recorded owner exception. PD0 independent web research remains mandatory after KB0, based on questions from standards and sanitized contextual terminology; draft remains unopened until both gates recorded. Recheck actual context use before candidate/review delivery (KB1). Site-specific law, limits, job titles, forms, IDs, confidential data and copied internal text must not be universalized. Previously delivered artifacts are not retrospectively passed. Agent governance plus standalone evidence validator, not native CLI integration.
