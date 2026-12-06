# 口播营销内容决策与质检工作台 V4.2

[任务启动工作台](https://wakazhangjiahuang.github.io/content-decision-workbench-v4/workbench/?tab=tab1) · [五大资产库](https://wakazhangjiahuang.github.io/content-decision-workbench-v4/workbench/content.html) · [全链路核验](docs/scope-audit-v42.md)

选择赛道、平台、漏斗和体裁，填写本轮选题、受众、可表达事实、一手证据、授权和账号承接。就绪后复制完整启动 Prompt，在 ChatGPT、WorkBuddy 或 Agent 会话附上相关资料。结构化导出为任务 JSON，可由 Skill 重验或重新导入网页。

## 口播营销决策与质检 Skill

用 `$spoken-marketing-decision` 接手工作台导出的任务 JSON。查看[从事实卡到签核和正式导出的执行说明](docs/spoken-marketing-decision.md)。

## 资料与范围

- [工程指导书原件](docs/口播营销内容决策与质检系统_V4.2工程落地指导书.docx)与[链路架构终版](assets/architecture-v42.webp)为本轮上传原件。原件中的旧口径以[现行范围核验](docs/scope-audit-v42.md)对照。
- SOP 只覆盖小红书、抖音与微信视频号。共有 [253 项分层检查](platform-sop/full-checklist.json)、[186 项 Q1](platform-sop/q1_checklist.json)、[工作簿](platform-sop/三平台内容SOP与Q1_20261203.xlsx)及[规则与公开依据](platform-sop/three_platform_rules_2026.json)。
- [GOLD-05](evals/acceptance/GOLD-05/)包含既有样稿、实际启动参数、完整 Prompt 与机器回归记录。它可用于演练启动链路，无需把旧样稿里的案例主张带入新任务。

## 维护

更新源文件时沿用现有编号和定位。私有账号及客户事实留在授权环境。先修改 `kernel/`、`tracks/`、`corpus/` 或 `platform-sop/` 内对应源文件，再重建和复测。维护环境需要 Python 3 与 Node 20+。

```bash
python3 scripts/build-docs.py
python3 -B skill/scripts/eval_regression.py > evals/regression-report.json
node scripts/build-bundle.mjs
node scripts/build-registry.mjs
node scripts/validate-kb.mjs
python3 -m http.server 8788
```

本地地址为 `http://127.0.0.1:8788/workbench/`。仓库的合并和发布由 [Pages 工作流](.github/workflows/deploy-pages.yml) 校验。
