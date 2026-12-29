<p align="center">
  <img src="assets/orca-keyflow.jpg" alt="Orca Keyflow" width="100%">
</p>

<h2 align="center">把任务交给 Bot，让它按难度选模型和思考强度</h2>

<p align="center">
  <a href="https://github.com/SENN-AI/orca-keyflow/actions/workflows/checks.yml"><img alt="Linux 和 Windows 测试" src="https://github.com/SENN-AI/orca-keyflow/actions/workflows/checks.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="MIT 许可证" src="https://img.shields.io/badge/License-MIT-08748B?labelColor=07243D"></a>
  <a href="README.en.md"><img alt="Read in English" src="https://img.shields.io/badge/Read_in-English-CC481D?labelColor=07243D"></a>
</p>

<p align="center">
  <a href="#快速开始">快速开始</a> · <a href="references/bot.md">日常 Bot</a> · <a href="references/project.md">项目指南</a> · <a href="references/selection.md">选模规则</a>
</p>

**Orca Keyflow** 是给 Orca Bot 和项目团队用的协作技能。你只跟一个 Bot 说话。它能自己处理小事，也能请别的模型查资料、写稿、挑错，最后给你一份合并好的结果。

## 快速开始

把这段话复制给能读取 GitHub 的 Orca Bot。用虚构材料试一次，无需 Git 仓库，也不用先安装。

```text
请读取下面的技能，给我一份两行周报。
https://raw.githubusercontent.com/SENN-AI/orca-keyflow/main/SKILL.md
核对哪些事还没完成。
周一决定周五试播，周三写完脚本，设备借用还没确认。
只在这里给草稿，不开其他会话，不外发。
```

> **本周完成**　周三写完了试播脚本。
>
> **接下来**　计划周五试播，设备借用待确认。

这次核对的关键在于，“计划试播”和“已经试播”差了一个事实。

### 让 Bot 安装并预览分工

```text
请把这个项目安装到当前 Bot 的技能目录。
https://github.com/SENN-AI/orca-keyflow
保留设置，遇到同名目录先停下。
检查本机有哪些模型和思考档位。
分别预览“整理会议纪要”和“排查跨模块故障”。
告诉我会选谁、为什么。只预览，不派单，不改默认模型。
```

Bot 无法直接下载时，可以[下载 ZIP](https://github.com/SENN-AI/orca-keyflow/archive/refs/heads/main.zip)，解压后让它读取 [SKILL.md](SKILL.md)。要手动安装，见[本地安装](#本地安装)。

## 同样是修复，为什么选了不同的模型？

![离线选模对照。修复按钮颜色选择 demo-mini 的 low 档，排查跨模块并发故障选择 demo-pro 的 xhigh 档。](assets/effort.svg)

左边只改一个属性。右边要找出多个模块在什么顺序下才会出错。Keyflow 会结合任务类型、复杂度、影响范围和预算，从当前工作区的模型目录里选型。

图中是[离线示例](examples/catalog.json)里的虚构型号。实际结果取决于你安装的执行器和它们支持的档位。

| 交给 Bot 的任务 | 档位 |
| --- | --- |
| 润色一段开场白 | `low` |
| 整理会议纪要 | `medium` |
| 设计活动首页 | `high` |
| 排查跨模块并发故障 | `xhigh` |
| 讨论全局架构取舍 | `max` |

把引号里的任务换成表中任意一条，就能离线查看选模结果和原因。

```sh
python3 scripts/keyflow.py plan "整理会议纪要" --catalog-file examples/catalog.json
```

[查看选模依据、预算与额度设置 →](references/selection.md)

## 哪些事可以一起做？

> “这三个选题里，哪个最值得拍？分头查资料、看受众，最后只推荐一个。”

![Bot 接到三个选题，分两路核实资料、分析受众，再汇总成一份建议。](assets/dispatch.svg)

核实资料和分析受众可以同时进行。写完公告再核对日期则要按顺序来，复核者得先看到同一份定稿。

| 你可以这样说 | Bot 会怎么做 |
| --- | --- |
| “你们分别想一遍，再讨论，最后你来定。” | 先各自判断，再把关键反例交回原模型，说明取舍。 |
| “接着昨天第三稿改，保留原文。” | 查找原事项、稿件版本和负责人，核实后续接。 |
| “登录页又报错了，看看上次漏了什么。” | 先复现，再按修改范围分工，用原来的步骤复测。 |
| “只告诉我进度。” | 查现有记录，不唤醒执行者，不重复开工。 |

**只装了一个模型也能用。** 要求独立复核时可以另开干净会话，并明确两次判断来自同一模型。

## 本地安装

在解压目录内运行。建议 Python 3.11 或更新版本，只需标准库。Windows 可将 `python3` 换成 `py -3`。

```sh
python3 scripts/keyflow.py demo
python3 scripts/keyflow.py demo --single
python3 install.py
```

前两条命令离线演示分工和选模，第三条只显示安装位置。确认位置后再运行安装命令。

```sh
python3 install.py --apply
```

默认安装到 `~/.agents/skills/orca-keyflow`，可用 `--skills-dir` 选择技能父目录。安装器不覆盖同名目录。按宿主规则重新加载技能，或在当前对话中直接读取入口文件。

> [!IMPORTANT]
> 真实派单需要可用的 Orca 会话、执行器和账号，可能产生费用。目录无法证明剩余额度或套餐权益。如果只允许套餐内模型，请先[配置费用范围](references/selection.md)。点名的型号或档位无法核实时会停止。

## 按需阅读

| 想解决的问题 | 打开这份说明 |
| --- | --- |
| 整理周报、做选题、写公告 | [日常 Bot](references/bot.md) |
| 分配写入范围、复现故障、并行验收 | [项目研发](references/project.md) |
| 找到适用的模型、设置预算、判断何时升档 | [自动选模](references/selection.md) |
| 派单、续接、找回中断的任务 | [调度命令](references/commands.md) |
| 区分用过几次审查和当前版本是否已审 | [审次核对](references/checker.md) · [交接单](templates/handoff.md) |

<details>
<summary><strong>维护者如何验证安装包</strong></summary>

在仓库根目录运行完整测试。

```sh
python3 -B -m unittest discover -s tests -v
```

[GitHub Actions](https://github.com/SENN-AI/orca-keyflow/actions/workflows/checks.yml) 在 Linux 和 Windows 上运行测试，Orca 接口由本地隔离进程模拟。真实账号、计费、工作区权限和送达结果要分别核实。公开反馈时请移除私有材料、配置、凭证及会话记录。

</details>

---

[Paul-Jeo/orca-flow](https://github.com/Paul-Jeo/orca-flow) 启发了按任务轻重分工、跨模型复核、同版并行审查和积累回归用例的做法。Keyflow 独立实现，与 Orca 官方无隶属关系。

**SENN-AI**　·　[MIT 许可证](LICENSE)　·　[English](README.en.md)　·　[回到快速开始](#快速开始)
