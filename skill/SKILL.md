---
name: content-decision-workbench-v4
description: "V4.2 口播营销内容决策与质检引擎。基于 3 维 12 块积木（平台×漏斗×体裁）+ 写审双脑解耦 + 代码硬门禁 + 动态 6 题原子是非题 + 人工改稿差分库，适用于插画、AI视频、温泉、技域、AI产品及传统建筑工程等全行业。"
---

# 口播决策与质检引擎 V4.2（瘦身总控）

本 Skill 仅保留 4 个确定性脚本（`intake.py` / `hard_gate.py` / `eval_regression.py` / `export_xlsx.py`），通过环境变量 `KB_ROOT`（默认当前仓库根目录）直接读取 `kernel/`、`tracks/`、`corpus/` 与 `platform-sop/`，彻底消除路径硬编码与历史补丁冲突。

## 严格 5 步执行流（禁止跳过或合并写审上下文）

1. **步骤 1–2｜事实建卡与 3 维路由（介入点 1）**：运行 `python3 skill/scripts/intake.py --track <行业> --platform <P-XHS|P-DY|P-WX> --funnel <G-L1..G-L4> --format <F1..F5> --evidence <L1..L5> --fact <事实卡.txt>`。脚本自动执行 6 条《跨维冲突表》防呆校验，检索最像的 2 条人工改稿差分（`corpus/edit_pairs.jsonl`），并输出纯净进攻写稿 Prompt 与动态 6 题质检清单。
2. **步骤 3｜进攻写稿脑（System 1 · 松绑）**：**严禁加载 `platform-sop/` 334 项合规表**。仅依据 `intake.py` 输出的纯净写稿 Prompt，针对同一选题生成 A/B/C 三版切入角度实质不同的完整口播（缺事实一律写 `[NEED: 缺失具体实证]`，严禁编造）。
3. **步骤 4｜代码硬门禁（0 AI 秒检）**：运行 `python3 skill/scripts/hard_gate.py --input <候选稿.json> --format <F1..F5> --evidence <L1..L5>`。命中字数超标、主副重复、AI 味黑名单、`[NEED:` 或 Calling 布置作业，立刻退回写稿脑局部修正。
4. **步骤 5｜独立防守质检脑（System 2 · 介入点 3）**：**必须新开独立子会话（无写稿历史）或换推理模型**，执行 `kernel/prompts/02_independent_judge_prompt.md`：① 三视角挑刺（买方/销冠/风控）→ ② 正反序 3 选 1 → ③ 动态 6 题逐句引证答 `1/0`。答 `0` 仅锁定已过关字段定向修补，**内环严格 <= 2 轮**；2 轮未过强制升级人终审（HITL）。
5. **步骤 6｜2 分钟人审、合规发布与改稿沉淀**：人核顺口度与事实授权，对照 `platform-sop/q1_checklist.json` 完成发布前 Q1 合规防封；运行 `export_xlsx.py` 导出十字段交付表；如有人工修改，30 秒追加 1 条 `edit_pairs.jsonl`。

## 改规则守门铁律
任何对 `kernel/` 规则或 Prompt 的修改，必须先运行 `python3 skill/scripts/eval_regression.py`，确认 8 篇金稿 100% 放行 + 6 篇失败稿 100% 拦截后才可提交。
