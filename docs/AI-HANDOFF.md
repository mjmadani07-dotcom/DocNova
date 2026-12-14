# AI handoff — DocNova

Updated 2026-12-15. This file must be sufficient to route a fresh agent without chat memory.

## Identity and entry
Product DocNova, local root D:\Development\DocNova, private GitHub https://github.com/mjmadani07-dotcom/DocNova. Original DocForge checkout/repository are reference-only. Read root AGENTS.md, CURRENT-STATUS.md, SKILL-REGISTRY.md, then relevant workflow and ROADMAP.md. Local code/resources are ahead of the remote governance-only baseline; inspect them directly using authorized local tooling. The project contains an inherited document-engineering harness, not just a desktop Markdown converter. Folder plugins/docforge is a local prototype pack collection, not proof of installed ChatGPT tools. Read its actual files through the local executor and verify registry with CLI.

## Task-specific routing — highest priority for document requests
For a request to produce a professional competency training booklet:
1. Resolve pack `competency-training` (observed v2.3) using `python codex_workspace.py packs` or `python -m docforge.harness_cli packs`. Read full local QUALITY-GATES-2.3-fa.md, QUALITY-GATES-2.2-fa.md, CODEX-WORKFLOW.md, relevant START-HERE-fa.md guidance; then plugins/docforge/skills/competency-training/SKILL.md, pack.json, all applicable references including production-v2.1/Booklet-Template-v1.1.md, and shared docforge-markdown/SKILL.md + references. Legacy script/pack names are inherited implementation identifiers, not the product name.
2. Follow docs/BOOKLET-ACCEPTANCE.md. Inspect exact competency and assessment forms before draft; do not infer title, number of steps, knowledge headings or selected evaluation instruments. Use shared knowledge-base only with permitted scope, source disposition and applicability checks. Generalize industrial examples without misattributing site-specific rules. Exclude DACUM/SCID/AI and production metadata from learner text.
3. Use canonical project root `D:\Development\DocNova\projects\<ID>` for new harness projects, created via `python codex_workspace.py new <ID> --pack competency-training`. Existing external projects require explicit compatibility checks and codex_quality=true. Keep private inputs/output out of software Git. Do not confuse the external DocNova-Projects folder with the canonical harness layout.
4. Run real preflight, source register, revision mode, plan/allocation, ADEQUACY and research/visual registers; use prepare/review for each Knowledge, candidate assembly, global QA and actual shared render. Preserve checkpoints and progress. No fake pass, no independent generic converter as acceptance, no fabricated expert approval.
5. If local executor or sources are blocked, record actual stage and stop affected production. Do not silently use a superseded standard. See exact inherited commands in CODEX-WORKFLOW and QUALITY-GATES; inspect actual CLI help before invocation if uncertain.

## Current acceptance target
Owner requested D1T3 on 2026-12-15 as a cold-start acceptance test. Source paths from verified local inventory: D:\Docum\D1\D1T3\شایستگی D1T3-2.docx and D:\Docum\D1\D1T3\D1T3_فرم_استاندارد_ارزشیابی.docx. Their contents, title and official steps have not yet been validated. Do not infer them. Use only these exact sources and authorized supporting references. No full D1T3 production pass is claimed at this checkpoint.

## Other work
For software development, reconcile the inherited local source with GitHub, verify license/provenance and intended source manifest, isolate settings/credentials/runtime identity, run actual tests and keep local/remote parity. Preserve the full inherited harness roadmap rather than replacing it with a generic feature list. Record evidence and blockers in CURRENT-STATUS. Never claim local sync based solely on a GitHub commit.
