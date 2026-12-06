"use strict";

const KB = window.KB_BUNDLE;
const $ = id => document.getElementById(id);
const fields = {
  track: "selTrack", platform: "selPlatform", funnel: "selFunnel",
  format: "selFormat", evidence: "selEvidence", cta: "inpCta"
};
const currentRoute = () => Object.fromEntries(Object.entries(fields).map(([key, id]) => [key, $(id).value]));
const fills = (key, rows) => $(fields[key]).replaceChildren(...rows.map(row => new Option(row.label || row.id + " · " + row.name, row.id)));
const stamp = () => new Date().toISOString().replace(/\D/g, "");
const templateId = "_template_new_track";
const labels = { illustration: "插画", "ai-video": "AI 视频", "hot-spring": "温泉", "jiyu-ai-dev": "技域 AI 开发", "ai-products": "AI 产品", [templateId]: "新赛道模板" };
const shapes = KB.blocks;
const marketing = KB.marketingMenu;
const ruleSnapshot = KB.platformRules2026;
const drafts = [...KB.corpus.golden, ...KB.corpus.negative];
let draftId = "DRAFT-" + stamp();
let currentDiffId = "DIFF-" + stamp();
let corpusSelection;
let selectedChecks;
let sopData, sopPage = 0;
const pageSize = 25;

const node = (tag, text, cls) => {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (cls) element.className = cls;
  return element;
};
const keys = new URLSearchParams(location.search);
const checksKey = "content-decision-v42-checked";
try { selectedChecks = new Set(JSON.parse(localStorage.getItem(checksKey) || "[]")); }
catch { selectedChecks = new Set(); }

function setAddress(key, value) {
  const url = new URL(location.href);
  if (value) url.searchParams.set(key, value);
  else url.searchParams.delete(key);
  history.replaceState(null, "", url);
}
function selectTab(id, focus = false) {
  const tab = $("nav-" + id);
  if (!tab) return;
  for (const button of document.querySelectorAll("[data-tab]")) {
    const active = button === tab;
    button.setAttribute("aria-selected", active);
    button.tabIndex = active ? 0 : -1;
    $(button.dataset.tab).hidden = !active;
  }
  if (focus) tab.focus();
  setAddress("tab", id);
  if (id === "tab3") loadSop();
}
function markResult(id, message, kind) {
  $(id).textContent = message;
  $(id).className = "result " + (kind || "");
}
function download(name, data, type) {
  const url = URL.createObjectURL(new Blob([data], { type: type + ";charset=utf-8" }));
  const link = node("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
const downloadJson = (name, value) => download(name + ".json", JSON.stringify(value, null, 2) + "\n", "application/json");
async function copyContent(pre, status) {
  try {
    await navigator.clipboard.writeText($(pre).textContent);
    $(status).textContent = "已复制当前内容。";
  } catch {
    $(status).textContent = "当前浏览器未允许复制，可下载 Markdown。";
  }
}
function chosen(route) {
  return [shapes.platforms.find(x => x.id === route.platform), shapes.funnels.find(x => x.id === route.funnel),
    shapes.formats.find(x => x.id === route.format)];
}
function conflicts(route) {
  return KB.conflicts.rules.filter(({ when }) =>
    (!when.platform || when.platform === route.platform) &&
    (!when.funnel || when.funnel === route.funnel) &&
    (!when.format || when.format === route.format) &&
    (!when.evidence_level_in || when.evidence_level_in.includes(route.evidence)));
}
function matchMarketing(route) {
  return {
    hooks: marketing.spoken_hooks.filter(item => item.formats.includes(route.format)).slice(0,3),
    bodies: marketing.body_formulas.filter(item => item.formats.includes(route.format)).slice(0,2),
    ctas: marketing.cta_comment_seeds.filter(item => item.funnels.includes(route.funnel)).slice(0,2),
    covers: marketing.cover_title_v4_principles.slice(0,3),
  };
}
function marketingGroups(route) {
  const match = matchMarketing(route);
  return [
    ["开场钩子", match.hooks.map(x => x.id + " · " + x.name + "｜" + x.spoken_structure)],
    ["正文公式", match.bodies.map(x => x.id + " · " + x.name + "｜" + x.structure + "｜需要 " + x.evidence_required)],
    ["Calling 种子", match.ctas.map(x => x.id + " · " + x.name + "｜" + x.pattern + "｜" + x.avoid)],
    ["封面原则", match.covers],
  ];
}
function renderMarketing(route) {
  const groups = marketingGroups(route);
  $("marketingSelection").replaceChildren(...groups.map(([title, rows]) => {
    const section = node("section");
    section.append(node("h3", title + " · " + rows.length + " 项"));
    const list = node("ul");
    list.append(...rows.map(string => node("li", string)));
    section.append(list);
    return section;
  }));
}
function invalidateWriter() {
  $("outWriterPrompt").textContent = "当前路由或事实卡已更新，请重新生成。";
  $("downloadWriter").disabled = $("copyWriter").disabled = true;
  $("writerStatus").textContent = "";
}
function invalidateAudit() {
  $("outJudgePrompt").textContent = "按当前内容运行硬门禁。";
  $("downloadJudge").disabled = $("copyJudge").disabled = $("downloadAudit").disabled = true;
  $("judgeStatus").textContent = "";
  $("handoffStatus").textContent = "";
  markResult("hardGateResult", "");
}
function refreshRoute() {
  const route = currentRoute(), hits = conflicts(route);
  renderMarketing(route);
  markResult("conflictBox", hits.length ? hits.map(hit => hit.id + " · " + hit.message).join("\n") : "当前三维组合未命中冲突表。",
    hits.some(hit => hit.level === "BLOCK") ? "block" : hits.length ? "warn" : "pass");
  const account = KB.tracks[route.track].accounts;
  $("accountStatus").textContent = account.status === "NEED_USER_FILL" ?
    "账号资料待回填，已确认的实际承接入口请手动输入。" : "核对账号原件并填写本轮实际开通的承接入口。";
  $("diffContext").textContent = [labels[route.track], ...chosen(route).map(row => row.name)].join(" / ");
  $("draftOrigin").textContent = [draftId, ...chosen(route).map(row => row.name), route.evidence].join(" · ");
  invalidateWriter();
  invalidateAudit();
  invalidateDiff();
}
function loadFacts() {
  const track = KB.tracks[$("selTrack").value];
  const data = track.external_data;
  $("txtFact").value = track.fact_sheet.trim() + "\n\n【外部资料原档】\n" +
    "热词：" + (data.hot_keywords || []).join("、") + "\n客户原问：" + (data.real_buyer_questions || []).join(" / ");
  $("inpCta").value = "";
  $("trackSource").href = "content.html?asset=" + (track.id === templateId ? "template-new-track" : track.id);
  refreshRoute();
}
function interpolate(text, values) {
  return text.replace(/\{\{([a-z0-9_]+)\}\}/gi, (match, key) => values[key] ?? match);
}
function buildWriter() {
  const route = currentRoute();
  if (conflicts(route).some(hit => hit.level === "BLOCK")) {
    $("writerStatus").textContent = "当前组合命中 BLOCK 规则，调整后再生成。";
    return;
  }
  const [p, g, f] = chosen(route);
  const score = row => 3 * (row.track === route.track) + 2 * (row.format === route.format) + (row.platform === route.platform) + (row.funnel === route.funnel);
  const pairs = [...KB.corpus.editPairs].sort((a,b) => score(b) - score(a)).slice(0, 2);
  const guides = [p.opening_guide, g.calling_slot, f.skeleton].map((value, i) => "- " + [p.name,g.name,f.name][i] + "：" + value).join("\n");
  const base = interpolate(KB.prompts.writer, {
    track: route.track, platform: p.name, funnel: g.name, format: f.name, evidence_level: route.evidence,
    account_cta_entry: route.cta.trim() || "[NEED: 核实本账号可用承接入口]", fact_card: $("txtFact").value,
    template_guide: guides, edit_pairs: pairs.map(row =>
      `[${row.id}]\n原句：${row.ai_bad_draft}\n改稿：${row.human_good_final}\n改因：${row.delta_reason}`).join("\n\n") || "本库暂无差分。"
  });
  const candidateText = marketingGroups(route).map(([title, rows]) =>
    "### " + title + "\n" + (rows.length ? rows.map(row => "- " + row).join("\n") : "本轮无匹配项。")
  ).join("\n\n");
  $("outWriterPrompt").textContent = base.trimEnd() + "\n\n## 本轮路由匹配的营销候选\n" +
    "用匹配钩子与正文骨架的不同组合形成三版。候选不足时依据事实卡调整切入角度。调用种子前核对现有账号权限与证据。\n\n" + candidateText + "\n";
  $("downloadWriter").disabled = $("copyWriter").disabled = false;
  $("writerStatus").textContent = "已按当前事实卡和路由生成。";
}
const readDraft = () => ({
  schema: "content-decision-draft-v1", id: draftId, ...currentRoute(),
  cover_main: $("chkCover").value, cover_sub: $("chkSubtitle").value, text: $("chkDraft").value
});
function runAudit() {
  const draft = readDraft();
  if (!draft.text.trim()) {
    markResult("hardGateResult", "请先填入候选稿正文。", "warn");
    return null;
  }
  const audit = evaluateDraft(draft, KB.hardGate);
  const pass = audit.verdict === "PASS", [p, g, f] = chosen(draft);
  markResult("hardGateResult", pass ? "PASS · 代码硬门禁通过，等待独立质检与人终审。" :
    "BLOCK · " + audit.violation_count + " 项退回\n" + audit.violations.map(row => row.code + " · " + row.detail).join("\n"), pass ? "pass" : "block");
  if (pass) {
    const questions = [...p.q_ids, ...g.q_ids, ...f.q_ids].map((id, i) => `${i + 1}. [${id}] ${KB.jev24.questions[id].text}`).join("\n");
    $("outJudgePrompt").textContent = interpolate(KB.prompts.judge, {
      platform: p.name, funnel: g.name, format: f.name, evidence_level: draft.evidence, dynamic_6_questions: questions
    }) + "\n\n## 待盲审的候选实稿\n" + draft.text;
  } else {
    $("outJudgePrompt").textContent = "请按硬门禁退回项修正后重新验稿。";
  }
  $("downloadAudit").disabled = false;
  $("downloadJudge").disabled = $("copyJudge").disabled = !pass;
  return {schema: "content-decision-audit-v1", draft, audit};
}
function loadDraft(data) {
  for (const key of ["track", "platform", "funnel", "format", "evidence"]) {
    if (!Array.from($(fields[key]).options).some(option => option.value === data[key])) throw new Error("无法识别草稿字段 " + key);
  }
  for (const key of ["id", "text", "cover_main", "cover_sub"]) {
    if (typeof data[key] !== "string") throw new Error("缺少有效草稿字段 " + key);
  }
  if (!/^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$/.test(data.id)) throw new Error("草稿 ID 无效");
  if ($(fields.track).value !== data.track) {
    $(fields.track).value = data.track;
    loadFacts();
  }
  draftId = data.id;
  $("chkCover").value = data.cover_main;
  $("chkSubtitle").value = data.cover_sub;
  $("chkDraft").value = data.text;
  for (const [key, control] of Object.entries(fields)) $(control).value = data[key] || "";
  refreshRoute();
}
async function importDraft(event) {
  const file = event.target.files[0];
  if (!file) return;
  try {
    const data = JSON.parse(await file.text());
    if (data.schema === "content-decision-draft-v1") {
      loadDraft(data);
      $("handoffStatus").textContent = "已导入草稿，可继续编辑。";
    } else if (data.schema === "content-decision-audit-v1" && data.audit && data.draft) {
      loadDraft(data.draft);
      const current = runAudit()?.audit;
      const signature = audit => JSON.stringify([audit.verdict, audit.violations.map(item => [item.code,item.layer])]);
      const match = current && signature(current) === signature(data.audit);
      $("handoffStatus").textContent = match ? "已导入回执，浏览器复算与回执一致。" : "已导入草稿，但回执与当前规则复算不一致。";
    } else throw new Error("请选择工作台草稿或 Skill 生成的回执");
  } catch (error) {
    $("handoffStatus").textContent = "导入失败：" + error.message;
  } finally { event.target.value = ""; }
}

async function loadSop() {
  if (sopData) return;
  $("q1Total").textContent = "正在加载原表索引…";
  try {
    const reply = await fetch("../platform-sop/full-checklist.json");
    if (!reply.ok) throw new Error("HTTP " + reply.status);
    sopData = await reply.json();
    const platforms = [...new Set(sopData.items.map(item => item.platform))];
    $("q1Platform").append(...platforms.map(platform => new Option(platform, platform)));
    $("q1Search").value = new URL(location.href).searchParams.get("sop") || "";
    if ($("q1Search").value) $("q1Scope").value = "all";
    renderSop();
  } catch {
    $("q1Total").textContent = "无法加载在线索引。请使用原始 XLSX 与 JSON 入口。";
  }
}
function renderSop() {
  if (!sopData) return;
  const query = $("q1Search").value.trim().toLowerCase(), platform = $("q1Platform").value;
  const list = sopData.items.filter(item =>
    ($("q1Scope").value === "all" || item.priority.includes("★Q1")) &&
    (!platform || item.platform === platform) &&
    (!query || Object.values(item).join(" ").toLowerCase().includes(query)));
  const pageCount = Math.max(1,Math.ceil(list.length / pageSize));
  sopPage = Math.max(0,Math.min(sopPage,pageCount - 1));
  const offset = sopPage * pageSize;
  $("q1Total").textContent = `${list.length} 项匹配 · 已勾选 ${selectedChecks.size} 项`;
  $("q1Page").textContent = `第 ${sopPage + 1} / ${pageCount} 页`;
  $("q1Prev").disabled = sopPage === 0;
  $("q1Next").disabled = sopPage + 1 === pageCount;
  const rows = list.slice(offset, offset + pageSize).map(item => {
    const row = node("tr"), checkCell = node("td"), source = node("td");
    const checkbox = node("input");
    checkbox.type = "checkbox";
    checkbox.checked = selectedChecks.has(item.id);
    checkbox.setAttribute("aria-label", "核对 " + item.id);
    checkbox.addEventListener("change", () => {
      if (checkbox.checked) selectedChecks.add(item.id);
      else selectedChecks.delete(item.id);
      try { localStorage.setItem(checksKey, JSON.stringify([...selectedChecks])); } catch {}
      $("q1Total").textContent = `${list.length} 项匹配 · 已勾选 ${selectedChecks.size} 项`;
    });
    checkCell.append(checkbox);
    source.append(node("strong", item.id), node("small", item.platform + " ｜ " + item.priority),
      node("small", [item.module,item.submodule,item.detail].join(" › ")), node("small", item.sheet + " · 原表第 " + item.row + " 行"));
    const basis = node("td", item.pitfall);
    basis.append(node("small", item.basis), node("small", item.source_note));
    row.append(checkCell, source, node("td", item.checkpoint), node("td", item.standard), basis);
    return row;
  });
  $("q1Body").replaceChildren(...rows);
}
function renderPlatformRules() {
  const platform = ruleSnapshot.platforms[$("rulePlatform").value];
  const scope = node("div");
  for (const [title, rows] of [
    ["原档归类 · 公开机制", platform.official_mechanism],
    ["原档归类 · 红线", platform.official_redlines],
    ["运营验证假设", platform.ops_hypotheses],
  ]) {
    const list = node("ul");
    list.append(...rows.map(row => node("li", row)));
    scope.append(node("h3", title), list);
  }
  const baseline = node("details",null,"record");
  baseline.append(node("summary","原档中的通用标识条目与来源"));
  for (const source of Object.values(ruleSnapshot.national_baseline)) {
    baseline.append(node("h3",source.title));
    if (source.requirement) baseline.append(node("p",source.requirement));
    if (source.tags) {
      const list = node("ul");
      list.append(...source.tags.map(tag=>node("li",tag)));
      baseline.append(list);
    }
    if (source.source?.startsWith("https://")) {
      const link = node("a","资料包引用来源");
      link.href = source.source;
      baseline.append(link);
    }
  }
  $("platformRulesBody").replaceChildren(scope, baseline);
}
function archiveTitle(text, label) {
  const inline = new RegExp("^ *(?:\\*\\*)?" + label + "[：:](?:\\*\\*)? *([^\\n]+)", "m");
  const nextLine = new RegExp("^[#* ]*(?:0[45][｜|] *)?" + label + "\\** *\\n([^\\n]+)", "m");
  return (text.match(inline)?.[1] || text.match(nextLine)?.[1] || "").trim().replace(/^\*\*|\*\*$/g, "");
}
function archiveDraft(item) {
  return {
    id: item.id, track: item.track, platform: item.platform, funnel: item.funnel, format: item.format,
    evidence: item.expected_verdict === "BLOCK" ? "L2" : "L3", cta: "",
    cover_main: item.cover_main || archiveTitle(item.text, "(?:封面主标题|主标题|标题)"),
    cover_sub: archiveTitle(item.text, "(?:封面副标题|副标题)"), text: item.text
  };
}
function renderCorpus() {
  const query = $("corpusSearch").value.trim().toLowerCase();
  const records = [...drafts, ...KB.corpus.editPairs].filter(item => JSON.stringify(item).toLowerCase().includes(query));
  const elements = records.map(item => {
    const detail = node("details", undefined, "record");
    detail.id = item.id;
    detail.open = item.id === corpusSelection;
    const metadata = [item.id, labels[item.track], item.title || item.orig_script_id || "人工改稿差分"].join(" · ");
    detail.append(node("summary", metadata));
    const text = item.text || [item.ai_bad_draft, item.human_good_final, item.delta_reason].join("\n\n");
    detail.append(node("p", [item.platform,item.funnel,item.format,item.expected_verdict].filter(Boolean).join(" / "), "badge"),node("pre", text));
    for (const [key, label] of Object.entries({clean_spoken_text:"口播净稿",author_tips:"作者提示",winning_mechanism:"成稿机制",failure_codes:"反例标签"})) {
      if (item[key]) detail.append(node("small", label),node("pre", Array.isArray(item[key]) ? item[key].join("\n") : item[key]));
    }
    const actions = node("div", undefined, "actions");
    if (item.text) {
      const go = node("button", "载入硬门禁"), md = node("button", "下载原稿", "secondary");
      go.addEventListener("click", () => { loadDraft(archiveDraft(item)); selectTab("tab2"); });
      md.addEventListener("click", () => download(item.id + ".md", item.text, "text/markdown"));
      actions.append(go,md);
    } else {
      const go = node("button", "载入差分编辑");
      go.addEventListener("click", () => {
        if ($(fields.track).value !== item.track) {
          $(fields.track).value = item.track;
          loadFacts();
        }
        for (const key of ["platform", "funnel", "format"]) $(fields[key]).value = item[key];
        refreshRoute();
        currentDiffId = item.id;
        $("diffBad").value = item.ai_bad_draft;
        $("diffGood").value = item.human_good_final;
        $("diffReason").value = item.delta_reason;
        $("diffGood").focus();
      });
      actions.append(go);
    }
    const link = node("a", "档案直达");
    link.href = "?tab=tab4&case=" + item.id;
    actions.append(link);
    detail.append(actions);
    return detail;
  });
  $("corpusList").replaceChildren(...(elements.length ? elements : [node("p","未找到匹配档案。","muted")]));
}
function invalidateDiff() {
  $("downloadDiff").disabled = true;
  $("outDiffJsonl").textContent = "生成后可下载当前 JSONL。";
  $("diffStatus").textContent = "";
}
function makeDiff() {
  const values = ["diffBad","diffGood","diffReason"].map(id => $(id).value.trim());
  if (values.some(value => !value)) {
    $("diffStatus").textContent = "请填齐修改前、修改后和改因。";
    return null;
  }
  const {track,platform,funnel,format} = currentRoute();
  const record = {id:currentDiffId,track,platform,funnel,format,ai_bad_draft:values[0],human_good_final:values[1],delta_reason:values[2]};
  $("outDiffJsonl").textContent = JSON.stringify(record);
  $("downloadDiff").disabled = false;
  return record;
}

fills("track", Object.values(KB.tracks).map(row => ({id:row.id,label:labels[row.id] || row.id})).sort((a,b) =>
  Number(a.id === templateId) - Number(b.id === templateId)));
fills("platform", shapes.platforms); fills("funnel", shapes.funnels); fills("format", shapes.formats);
$("selTrack").value = KB.tracks.illustration ? "illustration" : $("selTrack").value;
$("metaStats").textContent = `${Object.keys(KB.tracks).filter(id=>id!==templateId).length} 个赛道 · ${KB.corpus.golden.length} 篇金稿 · ${KB.q1Checklist.total} 项 Q1`;
loadFacts();
corpusSelection = keys.get("case");
for (const tab of document.querySelectorAll("[data-tab]")) {
  tab.addEventListener("click", () => selectTab(tab.dataset.tab));
  tab.addEventListener("keydown", event => {
    if (!["ArrowLeft","ArrowRight","Home","End"].includes(event.key)) return;
    event.preventDefault();
    const tabs = [...document.querySelectorAll("[data-tab]")], index = tabs.indexOf(tab);
    const next = event.key === "Home" ? 0 : event.key === "End" ? tabs.length - 1 :
      (index + (event.key === "ArrowLeft" ? -1 : 1) + tabs.length) % tabs.length;
    selectTab(tabs[next].dataset.tab, true);
  });
}
$("selTrack").addEventListener("change", loadFacts);
for (const key of ["platform","funnel","format","evidence","cta"]) $(fields[key]).addEventListener("input", refreshRoute);
$("txtFact").addEventListener("input", invalidateWriter);
for (const id of ["chkCover","chkSubtitle","chkDraft"]) $(id).addEventListener("input", invalidateAudit);
for (const id of ["diffBad","diffGood","diffReason"]) $(id).addEventListener("input", invalidateDiff);
$("buildWriter").onclick = buildWriter;
$("checkDraft").onclick = runAudit;
$("downloadDraft").onclick = () => downloadJson(draftId, readDraft());
$("downloadAudit").onclick = () => { const result = runAudit(); if (result) downloadJson(draftId + "-audit", result); };
$("importDraft").onchange = importDraft;
$("copyWriter").onclick = () => copyContent("outWriterPrompt","writerStatus");
$("copyJudge").onclick = () => copyContent("outJudgePrompt","judgeStatus");
$("downloadWriter").onclick = () => download("writer-prompt.md", $("outWriterPrompt").textContent, "text/markdown");
$("downloadJudge").onclick = () => download("judge-prompt.md", $("outJudgePrompt").textContent, "text/markdown");
for (const id of ["q1Search","q1Scope","q1Platform"]) $(id).addEventListener("input", () => { sopPage = 0; renderSop(); });
const ruleOptions = Object.entries(ruleSnapshot.platforms);
$("rulePlatform").replaceChildren(...ruleOptions.map(([id, value])=>new Option(value.name, id)));
if (ruleOptions.some(([id])=>id === keys.get("rules"))) {
  $("rulePlatform").value = keys.get("rules");
  $("platformRules").open = true;
}
$("platformRulesNote").textContent = "资料包原档 " + ruleSnapshot.version + "。" + ruleSnapshot.note + " 发布前请以适用的现行平台原文为准。";
$("rulePlatform").onchange = renderPlatformRules;
renderPlatformRules();
$("q1Prev").onclick = () => { sopPage--; renderSop(); };
$("q1Next").onclick = () => { sopPage++; renderSop(); };
$("exportChecks").onclick = () => {
  if (sopData) downloadJson("sop-checked", {source:sopData.source, items:sopData.items.filter(item => selectedChecks.has(item.id))});
};
$("corpusSearch").oninput = renderCorpus;
$("makeDiff").onclick = makeDiff;
$("downloadDiff").onclick = () => {
  const record = makeDiff();
  if (record) download(record.id + ".jsonl", JSON.stringify(record) + "\n", "application/x-ndjson");
};
renderCorpus();
selectTab(keys.get("tab") && $("nav-" + keys.get("tab")) ? keys.get("tab") : (corpusSelection ? "tab4" : "tab1"));
