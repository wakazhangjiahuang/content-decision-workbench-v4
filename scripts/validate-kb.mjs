import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const root=fileURLToPath(new URL('../',import.meta.url));
const read=key=>fs.readFileSync(path.join(root,key),'utf8');
const json=key=>JSON.parse(read(key));
const {prepareIntake,routeConflicts}=await import('../workbench/intake.js');
const {evaluateDraft}=await import('../workbench/gate.js');
const bundled=JSON.parse(read('workbench/data-bundle.js').replace(/^window\.KB_BUNDLE = /,'').trim().replace(/;$/,''));
const scope=bundled.intakeContract;
const rowOf=(platforms, id)=>platforms.find(item=>item.id===id);
const platforms=Object.keys(scope.platforms);
const names=new Set(platforms.map(id=>scope.platforms[id].label));
const routes=bundled.blocks;
assert.deepEqual(routes.platforms.map(row=>row.id),platforms);
assert.deepEqual(Object.keys(bundled.platformRules2026.platforms),platforms);
assert.equal(routes.funnels.length,4);
assert.equal(routes.formats.length,5);
assert.equal(Object.keys(bundled.jev24.questions).length,24);
assert.equal(bundled.conflicts.rules.length,6);
assert.deepEqual(Object.keys(bundled.tracks).sort(),Object.keys(scope.track_labels).sort());
for(const track of Object.values(bundled.tracks)) {
  assert.deepEqual(track.accounts.accounts.map(row=>row.platform),platforms);
  for(const row of track.accounts.accounts) {
    assert(row.enabled_cta.length===0 || row.status==='VERIFIED', 'unverified enabled_cta in '+track.id);
  }
}
for(const group of [bundled.corpus.golden,bundled.corpus.negative,bundled.corpus.editPairs]) {
  assert(new Set(group.map(row=>row.id)).size===group.length);
  for(const row of group) {
    assert(platforms.includes(row.platform) && rowOf(routes.funnels,row.funnel) && rowOf(routes.formats,row.format) && bundled.tracks[row.track],
      'invalid corpus route '+row.id);
  }
}
const sop=json('platform-sop/full-checklist.json'), q1=bundled.q1Checklist;
for(const table of [sop,q1]){
  const ids=new Set();
  assert.equal(table.total,table.items.length);
  for(const row of table.items) {
    assert(names.has(row.platform));
    const prefix=Object.values(scope.platforms).find(item=>item.label===row.platform).sop_prefix;
    assert(row.id.startsWith(prefix+'-'),row.id);
    assert(!ids.has(row.id),row.id);
    ids.add(row.id);
  }
}
assert.deepEqual(new Set(sop.items.filter(item=>item.priority.includes('★Q1')).map(item=>item.id)),new Set(q1.items.map(item=>item.id)));
assert(!/闲鱼|四平台|快手|B站|哔哩哔哩/.test(JSON.stringify([sop,q1])));
assert.equal(new Set(sop.notes.map(row=>row.platform)).size,3);
const workbook=fs.readdirSync(path.join(root,'platform-sop')).filter(name=>name.endsWith('.xlsx'));
assert.deepEqual(workbook,[path.basename(sop.source)]);

const sample={
  track:'ai-video', platform:'P-DY', funnel:'G-L2', format:'F2', evidence:'L3', claim_level:'L3',
  topic:'直播回放剪出第一条口播', audience:'有直播回放的小商家', viewer_task:'先剪哪一段',
  claim:'示例从可见回放流程拆解出客户问题、可见步骤和回应。', source:'evals/acceptance/GOLD-05/original.md',
  cta_status:'none', authorization:'public', duration:'60'
};
const ready=prepareIntake(bundled,sample);
assert.equal(ready.status,'READY');
assert(!/\{\{[a-z0-9_]+\}\}/.test(ready.prompt));
assert(ready.prompt.includes("不设置领取、留资、预约或购买"));
assert(!ready.prompt.includes("关键词领对照清单"));
for(const value of [sample.topic,sample.audience,sample.source,'10 独立评论','无写稿历史'])assert(ready.prompt.includes(value),value);
for(const override of [
  {source:''},{claim_level:'L5'},{authorization:'unknown'},{cta_status:'unknown'}, {platform:'P-UNKNOWN'},
  {funnel:'G-L4',cta_status:'none'}, {cta:'商品卡',cta_status:'confirmed',cta_source:''},
  {evidence:'L2',claim_level:'L2',claim:'已上线运行'}, {topic:'[NEED: 本地资料]'}
]){
  const gated=prepareIntake(bundled,{...sample,...override});
  assert(gated.status!=='READY' && !gated.prompt,JSON.stringify(override));
}
const given=prepareIntake(bundled,{...sample,cta_status:'confirmed',cta:'评论区',cta_source:'已查看本账号评论设置'});
assert.equal(given.status,'READY');
assert(given.prompt.includes("账号入口｜评论区"));
let matrix=0;
for(const p of routes.platforms)for(const g of routes.funnels)for(const f of routes.formats)for(const level of Object.keys(scope.evidence)) {
    const input={...sample,platform:p.id,funnel:g.id,format:f.id,evidence:level,claim_level:level, duration:f.id==='F5'?'18':'60'};
    const out=prepareIntake(bundled,input);
    assert(out.dynamic_6_questions.length===6 && new Set(out.dynamic_6_questions.map(x=>x.id)).size===6);
    assert(out.dynamic_6_questions.every(x=>x.text));
    assert.equal(out.status==="BLOCKED_BY_CONFLICT",routeConflicts(bundled,input).some(x=>x.level==="BLOCK"));
    matrix++;
}
const regression=json('evals/golden_regression_set_v1.json');
for(const [group,expected] of [[regression.positives,'PASS'],[regression.negatives,'BLOCK']]){
  for(const row of group)assert.equal(evaluateDraft({text:row.text,format:row.format,evidence:'L3',cover_main:'',cover_sub:''},bundled.hardGate).verdict,expected,row.id);
}

for(const f of ['app.js','gate.js','intake.js','catalog.js']){
  const check=spawnSync(process.execPath,['--check',path.join(root,'workbench',f)],{encoding:'utf-8'});
  assert.equal(check.status,0,check.stderr);
}
const registry=json('registries/index.json');
for(const entry of registry.entries)for(const file of entry.files) {
  assert(fs.statSync(path.join(root,file.path)).size>0,file.path);
}
console.log(JSON.stringify({status:'OK',platforms:routes.platforms.map(row=>row.name),sop:sop.total,q1:q1.total,
  tracks:Object.keys(bundled.tracks).filter(v=>!v.startsWith('_')).length,routeMatrix:matrix,textOnlyCases:regression.positives.length+regression.negatives.length}));
