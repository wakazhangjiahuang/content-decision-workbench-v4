"use strict";

function titlePairs(title) {
  const chars = Array.from(title.toLowerCase()).filter(char => /[\p{L}\p{N}]/u.test(char));
  return new Set(chars.length > 1 ? chars.slice(1).map((char, index) => chars[index] + char) : chars);
}

function markedLine(text, label) {
  return new RegExp("^\\s*\\["+label+"\\][ \\t]*(.+)$","im").exec(text)?.[1]?.trim() || "";
}

function evaluateDraft(draft, rules) {
  const { text, format, evidence, cover_main: main, cover_sub: sub } = draft;
  const hook = draft.hook_0_3 || "", calling = draft.calling || "";
  const scanned = [text,main,sub,hook,calling].join("\n");
  const violations = [];
  const add = (code, layer, detail) => violations.push({ code, layer, detail });
  const writer = "STEP_4_WRITER", proof = "STEP_3_EVIDENCE";
  if (new RegExp(rules.need_pattern,"iu").test(scanned)) add("UNFILLED_NEED_MARKER", proof, "含未补齐的 [NEED:] 占位符，严禁放行。");
  for (const word of rules.banned_ai_tells) {
    if (scanned.includes(word)) add("BANNED_AI_TELL", writer, "命中说教/AI味禁用词：" + word);
  }
  for (const word of rules.banned_direct_contact) {
    if (scanned.includes(word)) add("OFF_PLATFORM_CONTACT", "STEP_5_COMPLIANCE", "命中站外硬导流红线词：" + word);
  }
  for (const pattern of rules.calling_homework_patterns) {
    if (new RegExp(pattern, "u").test(calling || markedLine(text,"calling") || text)) add("CALLING_HOMEWORK_TRAP", writer, "Calling 命中给观众布置繁琐作业模式：" + pattern);
  }
  const coverLength = Array.from(main).reduce((size,char)=>size+(/\s/u.test(char) ? 0 : /[A-Za-z]/.test(char) ? rules.latin_letter_weight : 1),0);
  if (coverLength > rules.max_cover_main_chars) add("COVER_MAIN_TOO_LONG", writer, `主标题视觉字数超长（${coverLength} > ${rules.max_cover_main_chars}）`);
  const mainPairs = titlePairs(main), subPairs = titlePairs(sub);
  const denominator = Math.min(mainPairs.size, subPairs.size);
  const limit = rules.max_subtitle_overlap_ratio ?? 1;
  if (denominator && [...mainPairs].filter(pair => subPairs.has(pair)).length / denominator > limit) {
    add("SUBTITLE_OVERLAP", writer, "主副标题相邻字对重合率超过 " + Math.round(limit * 100) + "%");
  }
  const opening = hook.trim() || markedLine(text,"hook");
  const mainContent = draft.body?.trim() || markedLine(text,"judgment") || (hook.trim() ? text : "");
  const clean = value=>value.trim().replace(/[。！？.!?；;]+$/u,"");
  if (clean(opening) && (clean(opening) === clean(mainContent) || mainContent.split(/[。！？；\n]+/u).some(line=>clean(line)===clean(opening)))) {
    add("HOOK_DUPLICATED_IN_BODY",writer,"正文逐字重复了 0–3 秒开场。");
  }
  const textLength = Array.from(text.trim()).length;
  if (format === "F5" && textLength > rules.max_f5_total_chars) add("F5_TOO_LONG", writer, `F5 情绪氛围短稿超长（${textLength} > ${rules.max_f5_total_chars}字）`);
  for (const word of rules.evidence_overclaim_rules?.[evidence] || []) {
    if (scanned.includes(word)) add("EVIDENCE_OVERCLAIM", proof, `证据等级 ${evidence} 禁止越级主张：${word}`);
  }
  return { verdict: violations.length ? "BLOCK" : "PASS", violation_count: violations.length, violations };
}

if (typeof module !== "undefined") module.exports = { evaluateDraft };
