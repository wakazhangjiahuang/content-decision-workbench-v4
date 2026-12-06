import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const read = file => fs.readFileSync(path.join(root, file));
const parse = file => JSON.parse(read(file));
const config = parse('workbench.config.json');
const kernel = 'kernel/';
const checked = parse('platform-sop/full-checklist.json');
const q1 = parse('platform-sop/q1_checklist.json');
const report = parse('evals/regression-report.json');
const intake = parse('kernel/intake-contract.json');

function attachment(title, file) {
  const bytes = read(file);
  return { title, path: file, sha256: createHash('sha256').update(bytes).digest('hex'), size: bytes.length };
}

const modules = [
  ['guide-v42', '项目原件', 'V4.2 工程落地指导书', '六章、九张原表与书内原图。保留 Word 原件，另提供网页全文及 Markdown。',
    [['网页全文', 'workbench/guide.html'], ['原始 DOCX', config.inputs.guide], ['全文 Markdown', 'docs/guide-v42.md']]],
  ['architecture-v42', '项目原件', '三列一体化架构图（核验终版）', '主链 8 步、五大资产库、飞轮 6 节点与分层回退。原图中旧统计以本轮现行范围核验为准。',
    [['本轮上传 WebP', config.inputs.diagram], ['指导书内嵌原图 PNG', config.inputs.originalDiagram]]],
  ['scope-audit-v42', '项目原件', '三平台范围与全链路核验', '现行 SOP 范围、事实卡补齐、启动词与八步模块复测。',
    [['核验报告 Markdown', 'docs/scope-audit-v42.md'], ['自动核验脚本', 'scripts/validate-kb.mjs']]],
  ['routing-blocks', '库 1 · 决策方法', '三维 12 块积木与写稿方法', '3 平台 × 4 漏斗 × 5 体裁，按事实与选题选择。',
    [['12 块积木 JSON', kernel+'blocks/12_blocks.json'], ['完整任务启动模板', kernel+'prompts/01_offensive_writer_prompt.md'], ['输入与证据合同', kernel+'intake-contract.json']]],
  ['marketing-formulas', '库 1 · 决策方法', '营销公式、开场钩子与 Calling 候选', '保留公式与钩子的原有编号、证据要求和适用条件。路由仅抽取本轮匹配项。',
    [['营销公式菜单原始 JSON', kernel+'blocks/marketing_formulas_menu.json']]],
  ['quality-rules', '库 2 · 判据规则', '冲突、硬门禁与动态六题', '供路由、代码硬查和独立质检使用。',
    [['6 条冲突', kernel+'judges/conflict_rules.json'], ['硬门禁规则', kernel+'judges/hard_gate_rules.json'], ['24 题库', kernel+'judges/24_jev_questions.json'], ['独立质检 Prompt', kernel+'prompts/02_independent_judge_prompt.md']]],
  ['platform-sop', '库 2 · 判据规则', '三平台 SOP 与 Q1 速查', '现行 XLSX 含 '+checked.total+' 条流程检查项，其中 '+q1.total+' 条 Q1。网页保留 L1–L3 和来源依据。',
    [['三平台 XLSX', config.inputs.sop], [q1.total+' 项 Q1 JSON', 'platform-sop/q1_checklist.json'], [checked.total+' 项分层 JSON', 'platform-sop/full-checklist.json']]],
  ['platform-rules-2026', '库 2 · 判据规则', '三平台规则资料快照', '保留经核验的公开法律与平台资料入口，运营假设有独立标注。',
    [['三平台规则与原文链接 JSON', 'platform-sop/three_platform_rules_2026.json']]],
  ['corpus', '库 4 · 金稿与差分', '金稿、失败反例与人工改稿差分', '完整保留脚本、反例标签、原因和改稿差分。按原 ID 查阅。',
    [['金稿 JSONL', 'corpus/golden_scripts.jsonl'], ['失败反例 JSONL', 'corpus/negative_scripts.jsonl'], ['改稿差分 JSONL', 'corpus/edit_pairs.jsonl']]],
  ['GOLD-05', '库 4 · 金稿与差分', 'GOLD-05 直播回放改稿交接验收', '同一资产 ID 下关联完整金稿、实际修改稿、PASS 和 BLOCK 回执。',
    [['来源金稿集合', 'corpus/golden_scripts.jsonl'], ['原始 Markdown', 'evals/acceptance/GOLD-05/original.md'], ['V4.2 启动任务 JSON', 'evals/acceptance/GOLD-05/intake-v42.json'], ['完整启动词实测样例', 'evals/acceptance/GOLD-05/launch.md'], ['实际修改稿 JSON', 'evals/acceptance/GOLD-05/GOLD-05.json'], ['通过回执', 'evals/acceptance/GOLD-05/GOLD-05-audit.json'], ['缺证拦截回执', 'evals/acceptance/GOLD-05/failed-audit.json'], ['验收说明', 'evals/acceptance/GOLD-05/README.md']]],
  ['evaluation', '库 5 · 脚本与评测', '十字段交付与真实回归报告', '基线回归覆盖 8 篇金稿与 6 篇反例；文本和体裁进入硬门禁，预置标签和人评没有参与判断。',
    [['回归集 JSON', 'evals/golden_regression_set_v1.json'], ['本轮回归报告 JSON', 'evals/regression-report.json'], ['十字段 XLSX 导出脚本', 'skill/scripts/export_xlsx.py'], ['回归执行脚本', 'skill/scripts/eval_regression.py']]],
  ['skill-handoff', '库 5 · 脚本与评测', 'Skill、部署与网页数据交接', '网页导出草稿 JSON，Python 硬门禁可生成回执并导回。模型写审需另行启动。',
    [['新版 Skill 执行与签核', 'docs/spoken-marketing-decision.md'], ['新版流水线脚本', 'skill/scripts/marketing_decision.py'], ['V4.2 便携入口', 'skill/SKILL.md'], ['硬门禁脚本', 'skill/scripts/hard_gate.py'], ['路由脚本', 'skill/scripts/intake.py'], ['部署指南', 'DEPLOY_GUIDE.md'], ['GPT 部署 Prompt', 'GPT_DEPLOY_PROMPT.md']]],
];
const trackTitles = intake.track_labels;
for (const [id, title] of Object.entries(trackTitles)) {
  const base = 'tracks/' + id;
  const files = [['事实卡 Markdown', base+'/01_fact_sheet.md'], ['账号权限 JSON', base+'/02_accounts.json'], ['外部数据 JSON', base+'/03_external_data.json']];
  const media = path.join(root, base, 'assets');
  if (fs.existsSync(media)) for (const name of fs.readdirSync(media).sort()) files.push(['源信息卡', base+'/assets/'+name]);
  modules.push([id === '_template_new_track' ? 'template-new-track' : id, '库 3 · 行业资料', title, id === '_template_new_track' ? '用于补建新赛道，保留原有模板目录。' : '事实卡、账号承接与外部数据并列查看，账号字段沿用待回填状态。', files]);
}
const entries = modules.map(([id, category, title, summary, files]) => ({
  id, category, title, summary, url: 'workbench/content.html?asset='+id, files: files.map(([label, file]) => attachment(label, file))
}));

const sections = [
  { id: 'main', title: '主链 · 从事实到交付', points: [
    ['事实建卡', '选择赛道，核对事实、客户原问和账号权限。', 'workbench/?tab=tab1'],
    ['三维路由', '平台、漏斗、体裁过冲突表，锁定策略。', 'workbench/content.html?asset=routing-blocks'],
    ['证据核验', '按 L1–L5 判断主张边界及入口是否可用。', 'workbench/?tab=tab1'],
    ['进攻写稿', '生成写稿 Prompt，交给独立写稿会话。', 'workbench/?tab=tab1'],
    ['代码硬门禁', '筛查字数、重复、禁词、缺证和 Calling 作业陷阱。', 'workbench/?tab=tab2'],
    ['独立质检', '组装动态六题 Prompt，交给无写稿历史的新会话。', 'workbench/?tab=tab2'],
    ['合规与人终审', 'Q1 对照、顺口度、授权和事实由发布者核对。', 'workbench/?tab=tab3'],
    ['交付与数据回收', '十字段交付；发布后回收 CTR、收藏和有效咨询。', 'workbench/content.html?asset=evaluation'],
  ]},
  { id: 'libraries', title: '资产底座 · 五大专库', points: [
    ['决策与体裁方法', '三维积木、各体裁骨架与平台指南。', 'workbench/content.html?asset=routing-blocks'],
    ['判据、评分与规则', '冲突规则、题库、硬门禁和三平台 SOP。', 'workbench/content.html?asset=quality-rules'],
    ['行业与账号数据', '六个行业及一个独立建档模板。', 'workbench/content.html?asset=illustration'],
    ['金稿与改稿差分', '原稿、结构反例与人工改稿经验。', 'workbench/content.html?asset=corpus'],
    ['流程脚本与评测', '取用、扫描、回归、十字段 XLSX 导出。', 'workbench/content.html?asset=evaluation'],
  ]},
  { id: 'flywheel', title: '飞轮 · 从改稿到回注', points: [
    ['收集证据', '积累热门话题、人工改稿、打回原因及 7 天指标。', 'workbench/content.html?asset=guide-v42'],
    ['沉淀差分', '用原句、修改稿和改因导出 JSONL。', 'workbench/?tab=tab4'],
    ['回归守门', '先跑 14 条基线，再按指导书做独立盲评。', 'workbench/content.html?asset=evaluation'],
    ['分库回注', '结构、规则、事实或改稿分别回到对应来源。', 'workbench/content.html?asset=corpus'],
    ['分层回退', '方向、缺证或表达分别打回；两轮仍失败升级人审。', 'workbench/guide.html#section-2-2'],
    ['检索优先', '先取事实和相近的改稿差分，再生成稿件。', 'workbench/?tab=tab1'],
  ]}
];

const catalog = { ...config, counts: {
  sop: checked.total, q1: q1.total, tracks: Object.keys(trackTitles).length - 1, regression: report.details.length
}, entries, sections };
catalog.revision = createHash('sha256').update(JSON.stringify(catalog)).digest('hex');
fs.mkdirSync(path.join(root, 'registries'), { recursive: true });
fs.writeFileSync(path.join(root, 'registries/index.json'), JSON.stringify(catalog, null, 2) + '\n');

const sourceBase = 'https://github.com/' + config.repo + '/blob/main/';
const models = entries.map(entry => {
  const sources = entry.files.map((file, i) => ({
    id: entry.id + '-source-' + (i+1), title: file.title, publish: true,
    locator: sourceBase + file.path.split('/').map(encodeURIComponent).join('/')
  }));
  const sourceRefs = sources.map(source => source.id);
  return {
    sources,
    module: { id: entry.id, title: entry.title, summary: entry.summary,
      category: entry.category, tags: [entry.category], body: entry.summary, sourceRefs, records: [] },
    units: sources.map(source => ({ id: source.id+'-unit', sourceId: source.id, disposition: 'included', targets: [entry.id] }))
  };
});
const knowledge = { schemaVersion: 1, project: {
  name: config.name, description: '三列流程和五大资产库的 V4.2 原始资料索引。', repo: config.repo,
  pagesUrl: config.pagesUrl, template: 'jiyu', layout: 'cards',
  visual: { font: 'sans', density: 'comfortable', accent: '#1E3A8A' }
}, sources: models.flatMap(x => x.sources), modules: models.map(x => x.module),
  sourceUnits: models.flatMap(x => x.units), expected: { moduleCount: models.length }};
fs.writeFileSync(path.join(root, 'knowledge.json'), JSON.stringify(knowledge, null, 2) + '\n');
console.log('Indexed '+entries.length+' assets · '+catalog.revision.slice(0, 12));
