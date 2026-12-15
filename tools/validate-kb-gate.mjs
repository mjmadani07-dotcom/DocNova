// Standalone evidence validator. Does not verify truth of statements or integrate with native CLI.
import fs from 'node:fs';
function validate(mode, report, expected, kb0) {
  const errs=[];const must=(ok,msg)=>{if(!ok)errs.push(msg)};
  const str=x=>typeof x==="string"&&x.trim().length>0;
  const arr=x=>Array.isArray(x)?x:[];
  const eq=(a,b)=>a.length===b.length&&new Set(a).size===a.length&&a.every(x=>b.includes(x));
  const required=arr(expected.knowledge_ids);const ids=arr(expected.catalog_ids);
  must(str(report.booklet_code)&&report.booklet_code===expected.booklet_code,"booklet identity mismatch");
  must(required.length>0&&new Set(required).size===required.length,"invalid expected knowledge IDs");
  must(report.status==="PASS","only explicit PASS can clear gate; exceptions require separate owner decision");
  if(mode==="kb0"){
    must(ids.length>0&&new Set(ids).size===ids.length,"empty/invalid expected catalog");
    must(str(expected.catalog_commit)&&report.catalog_commit===expected.catalog_commit,"catalog commit mismatch");
    must(str(report.catalog_sha256)&&/^[a-f0-9]{64}$/i.test(report.catalog_sha256),"catalog hash missing");
    const records=arr(report.catalog_dispositions);
    must(eq(records.map(x=>x.source_id),ids),"catalog disposition coverage mismatch");
    const selected=records.filter(x=>x.disposition==="selected");
    must(selected.length>0,"no selected contextual source");
    for(const x of records){
      must(str(x.reason),"disposition reason missing: "+x.source_id);
      must(["selected","excluded_reviewed","excluded_verified_metadata","blocked_nonmaterial","permission_denied_nonmaterial"].includes(x.disposition),"unresolved/invalid disposition: "+x.source_id);
      if(x.disposition!=="selected")must(str(x.evidence_locator)&&x.material_gap===false,"unverified exclusion or material gap: "+x.source_id);
    }
    must(report.inventory_reconciled===true&&Array.isArray(report.uncatalogued_dispositions),"inbox inventory not reconciled");
    for(const x of arr(report.uncatalogued_dispositions))must(str(x.path)&&str(x.reason)&&str(x.evidence_locator)&&x.material_gap===false&&["excluded_reviewed","excluded_verified_metadata","blocked_nonmaterial","permission_denied_nonmaterial"].includes(x.disposition),"unresolved uncatalogued source; register selected sources in catalog first");
    const sources=arr(report.selected_sources);must(eq(sources.map(x=>x.source_id),selected.map(x=>x.source_id)),"selected source reconciliation mismatch");
    for(const x of sources){
      must(x.content_read===true&&x.context_permission_verified===true,"source not read/authorized: "+x.source_id);
      must(["path","identity_hash","verified_title","edition_status","owner","scope","locator","generalized_finding","limits","use_decision"].every(k=>str(x[k])),"source fields missing: "+x.source_id);
      must(/^[a-f0-9]{40}$|^[a-f0-9]{64}$/i.test(x.identity_hash||""),"invalid source identity hash: "+x.source_id);
      must(x.site_specific_not_universal===true&&x.confidentiality_checked===true,"scope/privacy checks missing: "+x.source_id);
    }
    const units=arr(report.unit_context);
    must(eq(units.map(x=>x.knowledge_id),required),"unit context coverage mismatch");
    for(const x of units){const refs=arr(x.source_ids);must(str(x.application)&&refs.every(id=>sources.some(s=>s.source_id===id)),"invalid unit evidence: "+x.knowledge_id);must(refs.length>0||str(x.no_specific_context_reason),"unit has no context or rationale: "+x.knowledge_id)}
    must(units.some(x=>arr(x.source_ids).length>0),"no substantive mapped use");
    must(sources.every(s=>units.some(u=>arr(u.source_ids).includes(s.source_id))),"selected source unmapped");
    must(Array.isArray(report.gaps)&&!report.gaps.some(x=>x.material!==false),"material context gaps");
    must(report.native_binding_planned===true,"native source binding not planned");
    const t=report.chronology||{};const a=Date.parse(t.standards_analysis_at),b=Date.parse(t.kb0_completed_at);
    must(Number.isFinite(a)&&Number.isFinite(b)&&a<=b,"invalid KB0 chronology");
    must(t.draft_opened_this_cycle===false&&t.pd0_started_this_cycle===false&&typeof t.prior_draft_exposure==="boolean","KB0 must precede PD0/current draft access");
  } else if(mode==="kb1"){
    must(kb0&&validate("kb0",kb0,expected).length===0,"valid prior KB0 receipt required");
    must(str(report.artifact_sha256)&&/^[a-f0-9]{64}$/i.test(report.artifact_sha256),"artifact hash missing");
    must(report.native_sources_bound===true,"native source binding missing");
    const rows=arr(report.unit_review);
    must(eq(rows.map(x=>x.knowledge_id),required),"KB1 knowledge coverage mismatch");
    for(const x of rows){const prior=arr(kb0?.unit_context).find(y=>y.knowledge_id===x.knowledge_id);must(str(x.artifact_locator)&&str(x.actual_application)&&x.generalization_checked===true&&x.privacy_checked===true&&x.technical_validity_checked===true&&x.status==="PASS","unit review incomplete: "+x.knowledge_id);must(eq(arr(x.source_ids),arr(prior?.source_ids)),"KB1 source mapping differs from KB0: "+x.knowledge_id);if(!arr(x.source_ids).length)must(str(x.no_specific_context_reason),"no context rationale: "+x.knowledge_id)}
    must(Array.isArray(report.findings)&&report.findings.every(x=>x.status==="resolved"),"unresolved KB1 findings");
  }else must(false,"unknown mode");
  return errs;
}
const [mode, reportPath, expectedPath, kb0Path] = process.argv.slice(2);
if (!['kb0','kb1'].includes(mode)||!reportPath||!expectedPath||(mode==='kb1'&&!kb0Path)) {console.error('Usage: node tools/validate-kb-gate.mjs kb0|kb1 report.json expected.json [kb0.json]');process.exit(2);}
const read=p=>JSON.parse(fs.readFileSync(p,'utf8'));
try {const errors=validate(mode,read(reportPath),read(expectedPath),kb0Path?read(kb0Path):undefined);console.log(JSON.stringify({status:errors.length?'FAIL':'PASS_EVIDENCE_STRUCTURE_ONLY',errors},null,2));process.exitCode=errors.length?1:0;}catch(e){console.error(e.message);process.exitCode=2;}
