# orca-keyflow

[![Checks](https://github.com/SENN-AI/orca-keyflow/actions/workflows/checks.yml/badge.svg)](https://github.com/SENN-AI/orca-keyflow/actions/workflows/checks.yml)
[![MIT License](https://img.shields.io/badge/license-MIT-24635a)](LICENSE)

**你只管说要什么。让一个主控接单、分工、核对结果，再回你一份能用的成品。**

Orca Keyflow 是给日常 Bot 和项目团队用的多模型协作 Skill。写周报、做调研、整理会议记录都能用。有一个模型就能开始，有多个模型可以分工、交叉核对。日常任务不需要代码仓库。

[试用一句话](#试用一句话) · [日常 Bot](references/bot.md) · [项目研发](references/project.md) · [进阶命令](references/commands.md) · [审次核对](references/checker.md)

## 试用一句话

把下面这段发给能读取 GitHub 的 Orca Bot 或项目主控。

```text
请读取 https://raw.githubusercontent.com/SENN-AI/orca-keyflow/main/SKILL.md
按它在这次对话里试用。把下面三句话整理成周报，核对有没有把计划写成已完成。
只回草稿，不外发，不开其他会话。
周一决定周五试播，周三完成脚本，设备借用还没确认。
```

你应当收到类似这样的内容。

> **本周完成**　试播脚本已于周三完成。
>
> **接下来**　计划周五试播，设备借用待确认。
>
> **核对结果**　目前没有试播完成或设备到位的证据。

想长期使用，可以把下一段也发给它。

```text
请把 https://github.com/SENN-AI/orca-keyflow 安装到当前 Bot 或项目能读取的技能目录。
保留原有设置，遇到同名目录不覆盖。检查可用的执行器，用通俗的话告诉我
谁适合写稿、查资料、做设计和复核。先预览分工，不发真实任务。
```

如果 Bot 无法下载或安装，可[下载 ZIP](https://github.com/SENN-AI/orca-keyflow/archive/refs/heads/main.zip)，解压后让它直接读 [SKILL.md](SKILL.md)。首次读说明不会自动安装或改变模型配置。

已有可用模型，想体验一次真正的分工？确认接受模型用量后，继续用上面的虚构材料说。

> 用 Keyflow 整理这三句话。允许用我已配置的执行器开一个会话写稿，再开一个会话独立核对。有不同模型就错开用。只交一份周报，告诉我谁实际参与了，不外发。

## 日常怎么用

| 你说 | 主控怎么做 |
| --- | --- |
| “把这段话改得更客气。” | 直接给改稿，不额外起人 |
| “先让另一个模型独立想一遍，你俩碰撞一下，最后你来定。” | 先各自判断，再把关键反例交回原执行者，主控给出取舍与依据 |
| “比较三个选题。资料和受众分开看，最后只给我一个推荐。” | 经授权后并行查证独立问题，主控说明依据和取舍 |
| “根据会议纪要写公告，再找另一个模型挑错。” | 先起草，再让独立会话对照原材料核对数字、日期和遗漏 |
| “昨天那份做到哪了？只查进度。” | 查原事项和执行者，不唤醒旧任务，不重复做 |
| “修复登录页报错，按钮样式也要调整。” | 读项目约定，按写入范围和依赖安排修复、界面与验证，保留同例复测证据 |

Bot 也能管项目。原事项追踪的是**谁在做、交付给谁**，项目版本决定**哪次结果还能用**。交接时两种信息都要保留。

## 它怎样选模型

| 成果 | 无配置时优先尝试的执行器 |
| --- | --- |
| 起草、整理 | Kimi |
| 页面、视觉、交互 | Antigravity |
| 第二意见与讨论 | 优先 Antigravity，已知主控时尽量错开 |
| 调研、方案、工程、验收 | Codex |
| 独立复核 | 有作者信息时尽量换执行器，否则用新会话 |

优先项没有安装时从本机可用名单里选。你可以[自定义角色映射](examples/config.json)。点名的执行器、模型或思考强度不可用时会停下说明。执行器名不保证底层模型、价格或额度。不同服务商接收材料前，先核对授权与数据范围。

## 工具能做什么

- **零配置体验**　只读 Skill 即可使用流程。配套脚本用 Python 标准库，不需要 pip 或本项目专用密钥。
- **真实调度**　已配置的 Orca 会话可以通过原生接口派发、续接、查看状态和核对回执。只有授权范围内的任务才执行。脚本的真实启动与续接都需要显式 `--launch` 和请求键，可能产生模型费用。
- **交接防重**　原事项与执行记录是依据。本机相同请求键重复提交会被拦住。跨设备或绕开脚本时，仍需由主控在原系统核实。脚本没有给执行器加权限沙箱。
- **版本验收**　两轮审查分别覆盖 A、B，改到 C 后仍然已用两轮，但 C 还没有报告。[离线核对工具](references/checker.md)把这两件事分开计算。交付可复用[交接单](templates/handoff.md)。

## 安装和验证

下载解压后在目录中运行。建议 Python 3.11 或更新版本。Windows 可将 `python3` 换成 `py -3`。

```sh
python3 scripts/keyflow.py demo
python3 scripts/keyflow.py demo --single
python3 install.py
```

前两条离线演示分工，第三条只预览安装位置。需要安装时运行 `python3 install.py --apply`。默认写入用户主目录下的 `.agents/skills/orca-keyflow`，可用 `--skills-dir` 选择当前 Bot 或项目自己的技能父目录。安装器只创建新目录并复制技能文件。按宿主规则重新加载技能，或让主控直接读取入口文件。

在实际 Orca 会话的工作目录中，用脚本绝对路径执行 `doctor`。真实调度需要本机 Orca CLI、可用的执行器和有效的账号。目录可见不代表已登录。首次使用先看[调度与恢复手册](references/commands.md)。

```sh
python3 -B -m unittest discover -s tests -v
```

CI 在 Linux 和 Windows 上运行命令行测试。Orca 接口由隔离的离线进程模拟，测试不会调用真实模型。请不要在公开 Issue 和 PR 中提交私有材料、配置、凭证或会话记录。

## 来源与许可

[Paul-Jeo/orca-flow](https://github.com/Paul-Jeo/orca-flow) 启发了按任务轻重分流、跨模型复核、让 CI 与审查并行及把重复故障转成回归检查的做法。Keyflow 独立实现了面向日常 Bot 和项目的流程，未复制该仓库源码。本项目与 Orca 官方无隶属关系。

[MIT License](LICENSE) · SENN-AI
