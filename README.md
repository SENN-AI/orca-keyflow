<p align="center">
  <img src="assets/orca-keyflow.jpg" alt="Orca Keyflow" width="100%">
</p>

<h2 align="center">你提需求，Bot 负责分工</h2>

<p align="center">
  <a href="https://github.com/SENN-AI/orca-keyflow/actions/workflows/checks.yml"><img alt="Linux 和 Windows 测试" src="https://github.com/SENN-AI/orca-keyflow/actions/workflows/checks.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="MIT 许可证" src="https://img.shields.io/badge/License-MIT-08748B?labelColor=07243D"></a>
  <a href="README.en.md"><img alt="Read in English" src="https://img.shields.io/badge/Read_in-English-CC481D?labelColor=07243D"></a>
</p>

<p align="center">
  <a href="#快速开始">快速开始</a> · <a href="references/bot.md">日常 Bot</a> · <a href="references/project.md">项目指南</a> · <a href="references/selection.md">选模规则</a>
</p>

**小事直接做，需要时 Bot 再请另一个模型复核。** 装好后，支持自动识别技能的 Bot 能听懂日常说法，无需记住 Keyflow 的名字。你指定的主模型照常工作。

| 你直接说 | Bot 怎么做 |
| --- | --- |
| “帮我整理两行周报。” | 当场整理，省去查模型和开新会话的时间。 |
| “你确定吗？” | 回到原文核对数字和日期。 |
| “让另一个模型复核刚才的周报。” | 在授权范围内，把原始记录和现有稿子交给一位复核者，不重新起草。 |

### 它能帮我省哪些事？

- **少花时间选模型。** 润色几句话可以直接做。排查偶尔才出现的程序故障，就让模型多想几步。
- **少当传话人。** 三个选题只能拍一个？让不同模型分头查资料、看受众，Bot 汇总后给你一个建议和理由。
- **接着上次做。** 说“接着第三稿改”，Bot 会先找原稿和处理记录。只问进度时，不重复开工。

**“这个项目值不值得做？认真研究一下，给我一个明确建议。”** 这样问，Bot 可以先列出分工。你同意后，它让两个模型各自判断，再把分歧交回原作者，最后给你一个结论。只有一个模型时，也可以另开会话再检查一遍。

你决定哪些材料能交给其他模型、预算是多少、是否对外发送。多一次复核可能多用额度，也可能漏掉错误。

## 快速开始

把下面这段话复制给能读取 GitHub 的 Orca Bot。不需要写代码或安装，也不会要求它调用其他模型。

```text
请读取下面的技能，只在当前对话里试用。
https://raw.githubusercontent.com/SENN-AI/orca-keyflow/main/SKILL.md
把以下记录整理成两行周报，分清已完成和待办。
本周计划写 8 条脚本。小夏周三完成了 5 条。
到周四中午，她改了其中 2 条的标题，
又写完了计划里的另外 1 条。
计划周五晚 8 点试播，场地还没定。
小周负责在周四下午 4 点前确认场地。
没写明的事标出来，不开其他会话，不外发。
```

**看看它有没有抓住两个细节。** 改标题不算新写，剩下的脚本也没有指定谁来写。

> **已完成**　截至周四中午，小夏写完了 8 条脚本中的 6 条，其中 2 条改了标题。
>
> **待办**　剩下 2 条的负责人和截止时间未注明。计划周五晚 8 点试播，小周须在周四下午 4 点前确认场地。

<details>
<summary><strong>真实跑过吗？看一次周报改稿和一次程序排错</strong></summary>

两次实测都用了虚构材料和真实的 Orca 会话。Bot 按步骤调用 Keyflow，每一步的型号和思考档位由脚本自动选择。

- **写周报。** 负责起草的模型用了 `medium` 档，擅自把剩下两条脚本也分给了小夏。另一个模型按 `high` 档启动复核，指出原文没这样安排，还问新写的那条算不算在原定 8 条里。Bot 补清测试条件，交回原会话修改。最终稿保留了 6 条的完成数，把剩余工作的负责人和截止时间标为“未注明”。上面的练习已补清计数条件。
- **查搜索框偶尔显示旧结果的原因。** 这次选了 `xhigh` 档。我们按“苹果 → 香蕉 → 苹果”的顺序搜索，让三次结果倒过来返回。用小程序重放时，原写法在 3 次返回中显示错了 2 次，只比关键词仍错 1 次。按模型建议给每次搜索编号、只接收最新编号的结果，3 次都显示正确。

旧版实测中，初稿写完后还需要提醒一次，才收到完成回报。给复核者补充说明也多触发了一次回复，内容重复，只算一次复核。这两次实测没有比较耗时或费用。

</details>

### 一次真实讨论，改掉了什么？

读书会卖出 12 张票才回本。15 人说感兴趣，6 人愿意付订金。要不要订场？

一个模型建议等 12 人付了订金就订场。另一个指出，**愿付订金、实际付订金、买了票是三件事**。最后的建议是先免费登记，订场截止前实际售出至少 12 张再订场。

这次用虚构数据实跑了三步。重复交给 Bot 同一个完成通知时，没有多开任务。主控 Bot 需要接收每一步的完成通知。只有草稿没有正式回报时，后面的步骤会暂停。

[查看怎么分工、单独请 DeepSeek 和核对费用 →](references/flow.md)

### 让 Bot 安装并预览分工

```text
请把这个项目安装到当前 Bot 的技能目录。
https://github.com/SENN-AI/orca-keyflow
保留设置，遇到同名目录先停下。
检查本机有哪些模型和思考档位。
分别预览“整理周报并复核”和“排查跨模块故障”。
告诉我会选谁、为什么。只预览，不派单，不改默认模型。
```

安装时的预览方便你了解分工。日常直接说需求即可。只在确需协作时，Bot 才根据任务难度和预算选择执行者与思考强度。

Bot 无法直接下载时，可以[下载 ZIP](https://github.com/SENN-AI/orca-keyflow/archive/refs/heads/main.zip)，解压后让它读取 [SKILL.md](SKILL.md)。要手动安装，见[本地安装](#本地安装)。

## 同样是修复，为什么选了不同的模型？

![离线选模对照。修复按钮颜色选择 demo-mini 的 low 档，排查跨模块并发故障选择 demo-pro 的 xhigh 档。](assets/effort.svg)

这是明确让 Bot 另找人修复时的选模对比。平时只改按钮颜色，主控直接改完并检查即可。

图中是[离线示例](examples/catalog.json)里的虚构型号。实际结果取决于你安装的执行器和它们支持的档位。

| 交给 Bot 的任务 | 档位 |
| --- | --- |
| 润色一段开场白 | `low` |
| 整理会议纪要 | `medium` |
| 设计活动首页 | `high` |
| 排查跨模块并发故障 | `xhigh` |
| 讨论全局架构取舍 | `max` |

下面第一条查看默认处理方式，第二条用 `--role write` 明确预览委派给写作者时的选模结果。

```sh
python3 scripts/keyflow.py plan "整理会议纪要"
python3 scripts/keyflow.py plan "整理会议纪要" --role write --catalog-file examples/catalog.json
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

在解压目录内运行。建议 Python 3.11 或更新版本，核心功能只需标准库。可选的 DeepSeek 聊天还需要 Node.js 和兼容的 Orca 桌面版。Windows 可将 `python3` 换成 `py -3`。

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
