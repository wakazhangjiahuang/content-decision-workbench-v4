# 口播营销内容决策与质检工作台 V4.2

[独立操作工作台](https://wakazhangjiahuang.github.io/content-decision-workbench-v4/workbench/) · [流程与五大资产库](https://wakazhangjiahuang.github.io/content-decision-workbench-v4/workbench/content.html) · [V4.2 档案](https://wakazhangjiahuang.github.io/content-decision-workbench-v4/workbench/content.html?asset=guide-v42)

工作台以 V4.2 架构图为索引，按主链、五大资产库和飞轮呈现资料。四个操作页支持三维路由、写稿 Prompt 组装、代码硬门禁、SOP 核对及人工改稿差分。

最新资料源为 `content-decision-workbench-v4.2.zip`。V4.2 新增的营销候选已接入写稿路由，三平台规则快照可在 SOP 页逐平台查阅。

## 原件与标准数据

| 资料 | GitHub |
| --- | --- |
| V4.2 工程指导书 | [原始 DOCX](docs/口播营销内容决策与质检系统_V4.2工程落地指导书.docx) · [完整 Markdown](docs/guide-v42.md) |
| 链路架构 | [本轮 WebP](assets/architecture-v42.webp) · [书内原 PNG](docs/口播系统V4.2_一体化自进化完整链路架构图.png) |
| 四平台 SOP | [XLSX 原表](platform-sop/四平台通用SOP标准执行检查表_20261203.xlsx) · [334 项分层 JSON](platform-sop/full-checklist.json) · [243 项 Q1 原始 JSON](platform-sop/q1_checklist.json) |
| V4.2 新增资料 | [营销公式原始 JSON](kernel/blocks/marketing_formulas_menu.json) · [三平台规则原始 JSON](platform-sop/three_platform_rules_2026.json) |
| 金稿、反例和差分 | [语料目录](corpus/) · [回归集](evals/golden_regression_set_v1.json) · [实际回归报告](evals/regression-report.json) · [GOLD-05 试跑资料](evals/acceptance/GOLD-05/) |
| Skill 交接 | [Skill](skill/SKILL.md) · [交接与维护](DEPLOY_GUIDE.md) · [GPT 部署说明](GPT_DEPLOY_PROMPT.md) |

SOP 引用保留工作簿中的原始依据类别和日期。账号能力按各赛道源文件中的待回填状态显示。网页组装 Prompt 并执行代码硬查，独立写稿、模型质检、人终审和发布后数据回流适用各自运行条件。

## 维护

- 在原来的 `kernel/`、`tracks/`、`corpus/`、`platform-sop/` 或 `docs/` 更新资料，保留既有 ID 与来源路径。
- 运行以下步骤重建网页所需的资料并复验。新增或调整资料入口时维护 [档案生成脚本](scripts/build-registry.mjs) 与 [源文件配置](workbench.config.json)。

```bash
python3 scripts/build-docs.py
python3 skill/scripts/eval_regression.py > evals/regression-report.json
node scripts/build-bundle.mjs
node scripts/build-registry.mjs
python3 -m http.server 8788
```

本地打开 `http://127.0.0.1:8788/workbench/`。提交 `main` 后由 [Pages 工作流](.github/workflows/deploy-pages.yml) 校验生成文件并部署。
