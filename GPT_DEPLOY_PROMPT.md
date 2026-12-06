# ChatGPT／WorkBuddy／Agent 启动入口

打开工作台的「路由与写稿」，选择平台、漏斗和体裁，填写受众、选题、事实证据、授权及账号承接状态。校验就绪后复制「完整任务启动 Prompt」，在目标会话中附上事实卡列出的文件或材料。

已有 Skill 时可以同时提供任务 JSON。具备 Node 与 Python 时，用 `python3 skill/scripts/intake.py --packet 任务.json` 重验，并使用输出的最新 Prompt。仅有 Markdown 时按其中的锁定配置和材料执行。

写稿结束后，把候选和可核验证据交给独立质检会话。没有访问素材、运行脚本或另开会话能力时，明确标出仍待执行的环节。

使用 `$spoken-marketing-decision` 时，提交工作台 JSON 和当前原始素材，按[任务签核流程](docs/spoken-marketing-decision.md)交接。
