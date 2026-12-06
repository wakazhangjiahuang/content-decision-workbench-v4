"use strict";

function routeBlocks(kb, input) {
  return ["platform", "funnel", "format"].map((key, index) =>
    kb.blocks[["platforms", "funnels", "formats"][index]].find(item => item.id === input[key]));
}

function routeConflicts(kb, input) {
  return kb.conflicts.rules.filter(({ when }) =>
    Object.entries(when).every(([key, value]) => key === "evidence_level_in" ?
      value.includes(input.evidence) : input[key] === value));
}

function routeMarketing(kb, route) {
  const menu = kb.marketingMenu;
  return {
    hooks: menu.spoken_hooks.filter(item => item.formats.includes(route.format)).slice(0, 3),
    bodies: menu.body_formulas.filter(item => item.formats.includes(route.format)).slice(0, 2),
    ctas: menu.cta_comment_seeds.filter(item => item.funnels.includes(route.funnel)).slice(0, 2),
    covers: menu.cover_title_v4_principles.slice(0, 3)
  };
}

function marketGroups(matched, hasCta) {
  return [
    ["开场钩子", matched.hooks.map(x => x.id + " · " + x.name + "｜" + x.spoken_structure)],
    ["正文公式", matched.bodies.map(x => x.id + " · " + x.name + "｜" + x.structure + "｜需要 " + x.evidence_required)],
    ...(hasCta ? [["Calling 种子", matched.ctas.map(x => x.id + " · " + x.name + "｜" + x.pattern + "｜" + x.avoid)]] : []),
    ["封面原则", matched.covers]
  ];
}

function routeExternal(track) {
  const external = track?.external_data || {};
  const initial = external.verified_from_user_files || {};
  const weekly = external.pending_weekly_scrape || {};
  const known = list => (list || []).filter(x => typeof x === "string" && !x.trim().startsWith("[")).slice(0, 5);
  return [
    ["既有热词线索", known(initial.hot_keywords || external.hot_keywords)],
    ["既有买方痛点摘要", known(initial.real_buyer_pains)],
    ["新收集热词（统计来源待复核）", known(weekly.latest_hotwords)],
    ["原问摘录（原帖与日期需核对）", known(weekly.latest_comment_quotes || external.real_buyer_questions)]
  ].filter(([, values]) => values.length).map(([label, values]) => label + "：" + values.join("；")).join("\n");
}

function prepareIntake(kb, rawInput) {
  const input = Object.fromEntries(Object.entries(rawInput).map(([key, value]) => [key, typeof value === "string" ? value.trim() : value]));
  const contract = kb.intakeContract;
  const [platform, funnel, format] = routeBlocks(kb, input);
  const track = typeof input.track === "string" && Object.hasOwn(kb.tracks,input.track) ? kb.tracks[input.track] : undefined;
  const routeIssues = routeConflicts(kb, input);
  const gaps = [];
  const add = (id, message) => gaps.push({id, message});
  const present = value => typeof value === "string" && Boolean(value.trim()) && !/^\[(?:NEED|填写|待|请)/i.test(value);
  if (!track || input.track.startsWith("_")) add("TRACK", "请选择实用赛道，新赛道模板仅作建档参考。");
  if (!platform || !funnel || !format) add("ROUTE", "平台、漏斗和体裁必须全部选定。");
  for (const [key, label] of Object.entries(contract.required)) {
    if (!present(input[key])) add(key, "请补齐" + label + "。");
  }
  if (present(input.evidence) && !Object.hasOwn(contract.evidence,input.evidence)) add("EVIDENCE", "证据级别不在事实卡的 L1–L5 范围。");
  if (present(input.claim_level) && !Object.hasOwn(contract.evidence,input.claim_level)) add("CLAIM", "主张所需级别不在 L1–L5 范围。");
  if (contract.evidence[input.evidence] && contract.evidence[input.claim_level] && input.evidence < input.claim_level) {
    add("OVERCLAIM", "当前证据等级不足以支撑主张。请补实证或收窄主张后重新选择。");
  }
  if (present(input.claim) && (kb.hardGate.evidence_overclaim_rules[input.evidence] || []).some(word => input.claim.includes(word))) {
    add("CLAIM_WORDING", "当前事实表述含证据等级不支持的主张。请收窄表述或补充证据。");
  }
  if (present(input.authorization) && !Object.hasOwn(contract.authorizations,input.authorization)) add("AUTHORIZATION", "当前素材未确认可公开。请补授权或提供已获准的脱敏版本。");
  if (input.duration && (!/^\d+$/.test(input.duration) || Number(input.duration)<1)) add("DURATION", "目标时长须为正整数秒。");
  if (input.format === "F5" && input.duration && (Number(input.duration)<15 || Number(input.duration)>20)) add("F5_DURATION", "F5 情绪氛围型使用 15–20 秒。");
  const account = track?.accounts?.accounts?.find(row => row.platform === input.platform);
  const onFile = present(input.cta) && account &&
    (account.status || track.accounts.status) === "VERIFIED" && account.enabled_cta.includes(input.cta);
  const fromInput = input.cta_status === "confirmed" && present(input.cta_source);
  if (!["none", "confirmed", "unknown"].includes(input.cta_status)) add("CTA_STATE", "请选择本轮承接入口状态。");
  if (input.cta_status === "unknown") add("CTA_UNKNOWN", "承接入口待核验。可确认实际入口，或明确选择本轮不承接。");
  if (input.cta_status === "confirmed" && (!present(input.cta) || (!onFile && !fromInput))) add("CTA_PROOF", "请填写实际开通入口和账号后台核验依据。");
  if (input.cta_status === "none" && input.funnel === "G-L4") add("CTA_REQUIRED", "直接获客需要已开通的承接入口。");
  if (input.cta_status === "confirmed" && input.funnel === "G-L4") {
    if (!present(input.cta_action)) add("CTA_ACTION", "请填写读者完成的一个动作。");
    if (!present(input.cta_value)) add("CTA_VALUE", "请填写动作完成后可立即得到的具体回报。");
  }
  if (input.cta_status === "confirmed" && input.funnel === "G-L1" && !["评论区"].includes(input.cta)) {
    add("CTA_SEEDING", "拉新种草适用轻互动。请明确选择评论区、不承接，或调整漏斗。");
  }
  if (input.cta_status === "confirmed" && !contract.cta_options.includes(input.cta)) add("CTA_ENTRY", "请选择事实卡内的一个站内入口，站外入口不在本工作台范围。");
  const matched = routeMarketing(kb, input);
  const ids = [platform,funnel,format].flatMap(row => row?.q_ids || []);
  const questions = ids.map(id => ({id,...kb.jev24.questions[id]}));
  const blocked = routeIssues.some(row => row.level === "BLOCK");
  const output = { schema:contract.schema, input, status: blocked ? "BLOCKED_BY_CONFLICT" : gaps.length ? "NEEDS_INPUT" : "READY",
    gaps, conflicts:routeIssues, dynamic_6_questions:questions, matched_marketing_candidates:{
      hooks_3:matched.hooks,body_formulas_2:matched.bodies,cta_seeds_2:matched.ctas,cover_v4_principles:matched.covers
    }};
  if (output.status !== "READY") return output;
  const diffScore = row => 3*(row.track===input.track) + 2*(row.format===input.format) + (row.platform===input.platform) + (row.funnel===input.funnel);
  const refs = [...kb.corpus.editPairs].filter(row=>diffScore(row)>0).sort((a,b)=>diffScore(b)-diffScore(a)).slice(0,2);
  const cta = input.cta_status === "confirmed";
  const selected = marketGroups(matched, cta).map(([title, rows])=>
    title + "\n" + (rows.length ? rows.map(row=>"- "+row).join("\n") : "本轮无匹配项。")).join("\n\n");
  const values = {
    brief:[
      "赛道｜"+contract.track_labels[input.track], "发布平台｜"+platform.name,
      "漏斗目标｜"+funnel.name, "内容体裁｜"+format.name,
      "选题｜"+input.topic, "目标受众｜"+input.audience,"受众要解决的问题｜"+input.viewer_task,
      "证据与主张｜"+input.evidence+" 实证 / "+input.claim_level+" 主张。"+contract.evidence[input.evidence],
      "公开授权｜"+contract.authorizations[input.authorization],
      "目标时长｜"+(input.duration ? input.duration+" 秒" : input.format==="F5" ? "15–20 秒" : "依据表达所需时长，逐版报告预计秒数"),
      "账号入口｜"+(cta ? input.cta+"（"+(onFile ? "已核验账号档案" : input.cta_source)+"）" : "本轮仅做内容表达或轻互动，无外部承接动作"),
      ...(account?.status === "VERIFIED" && present(account.persona) ? ["账号口吻｜"+account.persona] : []),
      ...(cta && input.cta_action ? ["唯一动作｜"+input.cta_action] : []),
      ...(cta && input.cta_value ? ["即时回报｜"+input.cta_value] : [])
    ].map(line=>"- "+line).join("\n"),
    fact_card: "可表达事实｜"+input.claim+"\n证据与定位｜"+input.source+
      "\n随附资料｜"+(input.materials || "使用以上证据定位列明的材料")+
      (input.fact_card ? "\n赛道背景与边界｜"+input.fact_card : ""),
    external_context: routeExternal(track),
    template_guide:[platform.opening_guide,cta ? funnel.calling_slot : "Calling 只用自然的收束或轻互动，不设置领取、留资、预约或购买。",
      cta ? format.skeleton : format.skeleton.split(" -> ").slice(0,-1).join(" -> ")].map(row=>"- "+row).join("\n"),
    marketing_candidates:"本轮匹配项不超过 Top 3 钩子、2 公式、2 收口。证据不足时不套用相应公式。\n\n"+selected,
    edit_pairs: refs.length ? "参照结构和改因：\n"+refs.map(row=>"- "+row.id+"｜"+row.delta_reason).join("\n") : "暂无相近改稿记录。",
    judge_ids: ids.join("、")
  };
  output.prompt = kb.prompts.writer.replace(/\{\{([a-z0-9_]+)\}\}/gi,(match,key)=> {
    if (!Object.hasOwn(values,key)) throw new Error("未定义模板字段 "+key);
    return values[key];
  });
  return output;
}

if (typeof module !== "undefined") module.exports = { prepareIntake, routeBlocks, routeConflicts, routeMarketing, routeExternal, marketGroups };
