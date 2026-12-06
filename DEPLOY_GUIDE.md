# V4.2 启动、交接与部署

## 直接启动模型

在[工作台](https://wakazhangjiahuang.github.io/content-decision-workbench-v4/workbench/?tab=tab1)填好事实卡与三维路由。通过页面检查后复制右侧的「完整任务启动 Prompt」，在目标模型会话附上事实卡列出的资料。没有权限访问或证据不足时，执行端应暂停该项任务并列出缺料。

已有 Skill 或 Agent 环境可用结构化 JSON 稳定交接。网页和 CLI 共用任务校验与 Prompt 组装逻辑。

```bash
python3 skill/scripts/intake.py --packet V4.2-口播启动任务.json
```

Prompt 要求输出独立 A/B/C 十字段对象。浏览器可导入单个候选，也可先在本地用实际体裁与证据等级扫稿，输出回执再导回浏览器。

```bash
python3 skill/scripts/hard_gate.py --input A.json --format F2 --evidence L3 --receipt > A-audit.json
```

脚本返回码 `0` 代表硬查通过，`1` 代表拦截。硬查通过后发起无写稿历史的独立质检，安排人工终审。使用 [新版 Skill 签核流程](docs/spoken-marketing-decision.md)生成正式十字段表，XLSX 导出需要 `openpyxl`。

## 部署维护

使用现有 GitHub 仓库，并在 GitHub Pages 选择 GitHub Actions。将 [README](README.md#维护) 中的校验、构建与回归全部跑通后提交。发布入口维持 `/workbench/`。源范围和本轮核验参见[核验档案](docs/scope-audit-v42.md)。
