# Skill Doctor · Skill 体检助手

模型升级后，哪些 Skill 还值得保留？让日常使用的 Agent 从当前可用的技能清单出发，结合主力模型、工具条件和本机记录，说明哪些规则有独立价值，哪些可能拖慢工作或限制效果。

[下载 v2.2.1 安装包](https://github.com/zhuge661/skill-doctor/releases/download/v2.2.1/Skill-Doctor-v2.2.1.zip) · [老诸的 AI 朋友圈](https://laozhu-ai.com/skills#skill-22) · [English overview](#english)

## 快速开始

1. 下载上面的 ZIP 并解压，保留完整的 `skill-doctor` 文件夹。也可直接克隆此仓库，仓库根目录就是技能目录。
2. 请支持本地 Skill 的 Agent 安装此目录，或直接让它读取 [SKILL.md](SKILL.md)。先让 Agent 核对依赖和可读取的记录。
3. 把下面这段话发给 Agent。

```text
用 $skill-doctor 按我的主力模型体检当前可用的 Skill。
统计最近 30 天的使用情况，生成两份 PDF，告诉我优先改哪几处、原因和具体改法。
这次只诊断，不修改、不删除，也不运行对比测试。
```

Agent 优先识别日常模型。若识别有误，告诉它你实际用的模型名称即可。

## 你会得到什么

| 交付 | 内容 |
| --- | --- |
| 体检总结 | 总量、健康率、按日汇总的总体使用情况、单个 Skill 排行和可归属的 Token 用量 |
| 问题与建议 | 首页列出总数、健康数和待关注数，后面只列需要关注的项目，附理由、指令行号和建议 |
| 对话说明 | 优先解释最多 5 个问题，合并同一根因，说明要保留什么，并按实际情况提供下一步选项 |

**例子**　视频工作流要求每隔几秒切一次画面。这有利于快节奏混剪，也可能切断连续操作。可以保留口播同步和品牌规范，单独验证切镜规则。静态审阅只能提出风险，效果差异需要用实际任务对比。

## 怎么读数字

- 只统计当前可用的入口。同一路径的别名合并，内容或来源不同的同名入口分别标记。未启用的插件缓存与备份不进入主表。
- 健康率为健康项占已判断项的比例。证据不足单列。低频、篇幅长、模型版本更新均不能单独判定淘汰。
- 优先采用可核实的调用事件。Codex 本机数据库适配器只能识别符合要求的部分成功读取命令，按入口和对话轮次去重，查阅也可能计入。未观测到不等于从未用过。
- 正文 Token 估算只覆盖能核对的完整正文。它不代表完整会话用量或账单。具体口径见 [使用分析](references/usage.md)。

## 运行条件和隐私

需要能读取本机文件的 Agent。Python 3.10+ 用于采集和校验，生成 PDF 还需要 ReportLab 4 和可嵌入的中文 TrueType 字体。脚本优先使用本地缓存的 o200k_base 词表，条件不足会标注粗估。非 Codex 环境可以由 Agent 提供相同格式的调用事件，缺少记录时仍能做静态诊断。不同宿主的日志和权限可能不同。

体检默认只读，生成的工作文件保存在被检查目录之外。分享前请核对报告中的技能名称和使用习惯。不要公开清单 JSON、会话、日志、凭据或备份。使用联网 Agent 时，请先了解所用宿主的数据处理方式。

修改、停用、删除和对比实验分别由使用者的 Agent 依据授权执行。需要修改时先看差异、保留独有要求、备份并验证。选择查看方案不会触发写入。

## 开发与复核

- [识别范围](references/discovery.md) · [审阅方法与数据格式](references/diagnosis.md) · [PDF 生成](references/pdf.md)
- [主动汇报](references/conversation.md) · [对比评测](references/evaluation.md) · [优化](references/optimization.md) · [恢复](references/recovery.md)

脚本负责处理本地证据和排版。对内容是否过时、如何改进的判断由 Agent 完成。发布包只含运行所需的 Skill 文件。

## 设计参考

感谢 [Skill Audit](https://github.com/cth9191/skill-audit)、[Skill Judge](https://github.com/softaworks/agent-toolkit/tree/main/skills/skill-judge)、[ssamba1/skill-doctor](https://github.com/ssamba1/skill-doctor)、[Anthropic Skill Creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator) 和 [Skill Receipts](https://github.com/sjh9714/skill-receipts) 公开的审计与评测思路。

## English

Skill Doctor is an agent-guided, read-only review of installed skills. It checks the current agent catalog, preserves domain-specific instructions, distinguishes file reads from verified calls, and produces two PDF reports in Chinese. Download the release ZIP, extract the skill folder, and ask your agent to follow SKILL.md. Python 3.10+, ReportLab 4 and a Chinese TrueType font are required for the bundled PDF renderer. Review local data permissions before use.

[MIT License](LICENSE)
