# V4.2 一键部署与上线操作手册（10 分钟跑通）

## 第 1 步：创建 GitHub 新仓库并开启交互工作台网页
1. 在 GitHub 新建干净仓库（推荐名：`content-decision-workbench-v4`），将本压缩包解压后的全部文件上传至 `main` 分支根目录。
2. 进入仓库 **Settings → Pages → Build and deployment → Source**，选择 **GitHub Actions**。
3. 推送后 Actions 会自动执行两件事：① `node scripts/build-bundle.mjs` 编译前端数据；② `python3 skill/scripts/eval_regression.py` 跑通 14 篇黄金回归门禁，通过后自动发布在线工作台链接：`https://<你的用户名>.github.io/content-decision-workbench-v4/workbench/`。

## 第 2 步：在 GPT / WorkBuddy 中部署瘦身版 Skill
- **GPT / Codex 部署：**将本包中的 `skill/` 文件夹上传/打包为技能包，或把 `GPT_DEPLOY_PROMPT.md` 直接发给 GPT 让其按目录挂载 `skill/SKILL.md` 与 4 个核心脚本。
- **WorkBuddy 本地部署：**在 WorkBuddy 工作区执行 `git clone <仓库URL>`，将 `skill/` 注册为本地技能，设置环境变量 `KB_ROOT` 指向仓库根目录即可；停用旧版 76 脚本的 v3.8.3 避免冲突。

## 第 3 步：本地运行 14 篇黄金回归自检
```bash
node scripts/build-bundle.mjs
python3 skill/scripts/eval_regression.py
```
确认输出 `"status": "PASSED"`（8/8 金稿放行 + 6/6 失败稿拦截）。

## 第 4 步：补齐各赛道账号与外部热词（持续进化）
1. 在 `tracks/<行业>/02_accounts.json` 填入各平台真实账号与已开通的承接入口。
2. 每周从千瓜/灰豚/巨量算数复制 10–15 个热词与客户原问贴入 `03_external_data.json`。
3. 每次人工改稿后，在工作台 Tab 4 花 30 秒生成 JSONL 追加至 `corpus/edit_pairs.jsonl` 并 `git push`。

## 当前仓库与数据交接

本仓库已固定使用 [操作工作台](https://wakazhangjiahuang.github.io/content-decision-workbench-v4/workbench/) 与 [档案页](https://wakazhangjiahuang.github.io/content-decision-workbench-v4/workbench/content.html)。实际部署维护命令见 [README](README.md#维护)。

1. 在「金稿与改稿差分」打开实际资产，例如 [GOLD-05](https://wakazhangjiahuang.github.io/content-decision-workbench-v4/workbench/?tab=tab4&case=GOLD-05)，点击载入硬门禁。样例选用的 L1–L5 为试跑配置，正式稿请按自己的证据设定。
2. 编辑草稿并导出 JSON。浏览器和下方脚本共同读取 `kernel/judges/hard_gate_rules.json`。主副标题以去标点的相邻字对衡量重合，取交集占较短标题字对集的比例。
3. 用 Skill 的确定性脚本运行硬门禁，再把生成的回执导入网页。脚本返回码 `0` 表示通过，`1` 表示拦截。两种结果都可导回。

```bash
python3 skill/scripts/hard_gate.py --input GOLD-05.json --receipt > GOLD-05-audit.json
```

静态网页浏览器内可完成代码硬查和 Prompt 组装。独立模型评审、授权核对、人终审和真实七天运营数据需由实际流程提供。回归报告中的反例还会检查结构信号和既有标签。需要从十字段 JSON 导出 XLSX 时，使用 `export_xlsx.py`，安装依赖 `openpyxl`。

V4.2 路由与网页共用 `kernel/blocks/marketing_formulas_menu.json`。候选按体裁和漏斗匹配，数目取实际可用项。本轮有独立的 [GOLD-05 路由样例](evals/acceptance/GOLD-05/intake-v42.json)。[三平台规则快照](platform-sop/three_platform_rules_2026.json)保留资料包来源标签与日期。
