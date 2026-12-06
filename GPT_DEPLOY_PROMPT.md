# 给 GPT / Codex 的一键核验与部署提示词

请读取我上传的 `content-decision-workbench-v4.2` 仓库文件，严格执行以下 4 步部署核验（严禁退回旧版 v3.8.3 的 76 脚本结构）：
1. 运行 `node scripts/build-bundle.mjs` 确认 `workbench/data-bundle.js` 编译无报错。
2. 运行 `python3 skill/scripts/eval_regression.py` 确认 14 篇双样本回归测试 100% 通过（8/8 PASS + 6/6 BLOCK）。
3. 挂载 `skill/SKILL.md` 作为新的唯一口播生产与质检总控技能，严格执行“写稿脑（System 1，不读合规表）与独立质检脑（System 2，三视角挑刺+正反序3选1+动态6题是非题）”分离。
4. 向我汇报：仓库自检结果、GitHub Pages 工作台可用状态，以及各赛道 `02_accounts.json` 待我补充的字段清单。
