# 口播营销决策与质检

使用 `$spoken-marketing-decision` 或「口播营销决策与质检」私人插件执行 V4.2。工作台提供同一套三维路由、证据字段和启动材料。选择一份 `cdw-task-v1` JSON，或在没有脚本的会话里复制完整 Markdown 并附原件。浏览器显示 `READY` 后仍需核实来源和账号真实能力。

[在线工作台](https://wakazhangjiahuang.github.io/content-decision-workbench-v4/workbench/?tab=tab1) · [现行范围](./scope-audit-v42.md) · [启动契约](../kernel/intake-contract.json) · [执行脚本](../skill/scripts/marketing_decision.py)

## 完整执行路径

从核验后的 GitHub 提交运行脚本。需要 Python 3.10+、Node.js 20+ 和导出所用的 openpyxl。每次准备新的任务目录，在认可的审稿会话之间只交换该轮所需的证据摘录。客户原话、账号截图和授权文件留在用户的工作环境。

| 命令 | 输入 | 输出和失败去向 |
| --- | --- | --- |
| `prepare --job <目录> --task <工作台JSON> --evidence <证据JSON> --task-id <任务ID>` | 原件、可核对的摘录、授权和账号入口凭证 | 用工作台同源逻辑重建任务，留下知识库提交、现行题目和平台检查项。缺证或入口未开通时暂停写稿。 |
| `draft --job <目录> --candidates <候选JSON>` | 锁定同一受众和选题的 A/B/C 三个角度，分别附实稿与原件对应关系 | 逐篇运行确定性硬查，保存稿件版本。硬查失败的稿没有比选资格。 |
| `review-requests --job <目录>` | 至少两稿通过硬查 | 生成正序和反序两份请求。分别送到独立干净的审稿会话，保留真实回执来源。 |
| `assess --job <目录> --forward <回执> --reverse <回执>` | 两次回执，每次包含原题、逐字引文、失败去向和原件指向 | 对照输入与候选指纹，校验动态六题和三个营销判断。两场结论一致且通过后给出待人终审的签核指纹。硬查后不足两稿时可直接运行此命令取得返工范围。 |
| `export --job <目录> --approval <批准JSON> --output <正式稿.xlsx>` | 针对该指纹的真实人工批准与适用 SOP 记录 | 导出十字段 XLSX 并回读，与获批稿对照。另存 `delivery.json`。发布后的实际指标由发布者回填。 |

命令都使用前缀 `python3 -B skill/scripts/marketing_decision.py`。普通 GPT 会话也能输出候选稿、分开的审稿交接包，以及缺失项列表。只有执行脚本并取得真实审稿与人工签核的任务显示已正式交付。发布前以平台当时的页面规则、操作界面及操作者实际权限为准。

## JSON 交接字段

### 证据

`{"items":[…]}`。每项含 `id, kind, reference, locator, excerpt, supports, verified_by, authorization`。正式任务另填 `mode: observed`，由实际查看者记录。 `kind` 选 `text`、`media` 或 `account`。至少一项实际素材的 `reference` 与事实卡 `input.source` 完全一致。附件同时填证据文件同目录下的 `local_file` 与 `file_sha256`，网页原件使用可打开的 HTTPS 地址。媒体的 `locator` 写页码或时间段。账号凭证另填 `platform, entry`，`reference` 对应 `input.cta_source`，提供后台位置和最少必要摘录。

### 三稿候选

提交三个对象的数组。每项填 `id` （A/B/C），以及
`audience, topic, angle, cover_main, cover_sub, hook_0_3, bridge_3_8, body, calling, comment`。
`trace` 包含 `benefit, boundary, proof`。 `proof` 含一个或多个 `{evidence_id, field, script_quote}`，至少一个对应正文。从封面许诺追到正文兑现。若有已验证承接入口，填 `trace.entry, trace.action, trace.payoff`。正文应能让观众实际作出一个选择，入口和回报沿用事实卡。

### 独立回执

审稿会话只拿到一份请求、必要证据和任务要求，考察买方、转化和平台风险三个视角。每场记录真实会话或运行标识。填写 `request_digest, order, mode, session, origin, winner, perspectives, eliminated, angles_distinct, angle_reason, checks`。其中 `perspectives` 含 `buyer, conversion, risk`，`eliminated` 用其余入围稿 ID 作为键。每个 `checks` 项为 `{id, pass, field, quote, reason, return_to, evidence_ids}`。 `pass` 是布尔值。逐字引用题目指定的稿件字段。审稿请求包含稿件与原件的对应引文，正文兑现通过时还要填写本稿正文实际指向的原件 ID。失败项的 `return_to` 选 `route`、`evidence` 或 `writer`。同一候选需获得两份独立回执并通过动态六题与 CLICK、DELIVERY、ACTION。

正反序胜者冲突时暂停。人工记录选择依据。提交两份重新独立核验的报告时附 `--arbitration <JSON>`，其中含 `previous_digest, human, reason`，`previous_digest` 为原 `assessment-*.json` 的规范 JSON SHA-256。定位为表达问题时同一路由定向改稿，未指定字段保留原文。定位为路由或证据问题时，修正后一并用 `prepare --previous-job <原任务目录>` 衔接同一任务 ID。全任务最多两轮返工，未达标保留人工处理状态。

### 人工批准与导出

取得当前稿的实际用户终审后，由操作者记录 `approval_digest, candidate_id, mode, decision, human, origin, publication_checks, sop, additional_sop`。 `decision` 为 `approve`。 `publication_checks` 分别记录 `facts, authorization, account, platform_label, spoken_delivery` 的核对结论。 `sop` 按当前平台每个 Q1 的 ID 记录 `{status, reason}`，状态为 `pass` 或有事实依据的 `not_applicable`。 `additional_sop` 可用 ID 对应补充核对的通过依据。初审后稿件、证据或所用版本变动应重新验证。回执的会话来源和批准由人或受信执行端提供，程序核对记录关联与完整性。

测试任务使用 `--mode test`。测试稿保留标识，回执与人工记录不能作为正式任务的批准。发布后按同平台和同漏斗口径回填曝光、3 秒留存、收藏及有效咨询等实数，再提炼改稿差分。经核验和回测的规则变更才进入知识库。

## 复测

`python3 -B evals/test_marketing_decision.py` 验证任务启动、候选、独审、签核、导出回读及异常阻断。原 V4.2 资料、工作台导入导出、路由组合和回归集仍可用现有验证脚本检查。 [GOLD-05 交接样例](../evals/acceptance/GOLD-05/README.md)
