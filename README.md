# orca-keyflow

[![Checks](https://github.com/SENN-AI/orca-keyflow/actions/workflows/checks.yml/badge.svg)](https://github.com/SENN-AI/orca-keyflow/actions/workflows/checks.yml)
[![MIT License](https://img.shields.io/badge/license-MIT-24635a)](LICENSE)

**换人接手，审过几轮有据可查，当前版本还缺什么一目了然。**

Orca Keyflow 是一套给多 Agent 研发团队用的交接流程，附带一款离线审查次数核对工具。可以给 Agent 读，也可以单独运行 Python 脚本。无需账号、模型密钥或数据库。

> **Two reviews used. No report for the current revision.**
>
> A portable workflow and offline CLI for multi-agent handoffs. Keep the review count across revisions and check which reports still apply.

## 一个常见的误会

同一个 PR，第一位同事审了 A，第二位同事审了修复版 B。开发者又提交了 C。你新开一个会话，问“还能再审一次吗？”

| 版本 | 发生了什么 | 到这一版已用几轮 | 这一版有审查报告吗 |
| --- | --- | ---: | --- |
| A | 首轮发现离线保存会丢数据 | 1 | 有 |
| B | 复审发现断网重试会重复保存 | 2 | 有 |
| C | 修复重试逻辑，换人接手 | 2 | 没有 |

如果项目规定最多两轮，**C 已经用完审查次数，同时 C 还没有审查报告**。这两件事可以同时成立。主控应该说明缺口、完成必要验证并按项目规则处理，不能靠换会话再派一轮，也不能把 B 的结果算给 C。

## 跑一遍示例

准备 Git 和 Python 3.11 或更新版本。在终端执行下面的命令。Windows 可将 `python3` 换成 `py -3`。

```sh
git clone https://github.com/SENN-AI/orca-keyflow.git
cd orca-keyflow
python3 scripts/review_check.py "demo/notes#18" rev-c --limit 2 --input examples/limit.txt --complete
```

你会看到下面的结果。这个示例故意用满两轮，**退出码 1 是预期结果**。

```json
{"started": 2, "reported_at_head": 0, "limit": 2, "reasons": ["limit"]}
```

用同一条命令替换输入文件，还可以试另外两种情况。

| 输入文件 | 退出码 | 含义 |
| --- | ---: | --- |
| [room.txt](examples/room.txt) | 0 | 还有余量。是否需要再审由主控判断 |
| [limit.txt](examples/limit.txt) | 1 | 两轮用完，停止派审 |
| [uncertain.txt](examples/uncertain.txt) | 2 | 上次请求有没有启动还不清楚，先去查原回执 |

`--complete` 表示你已核实所有相关来源。脚本只检查你提供的记录，不会联网查 PR、启动 Agent、锁定并发任务或批准合并。完整规则见[输入格式与返回值](references/checker.md)。

## 放进现有工作流

**给 Agent 使用**　让它读取本仓库的 [SKILL.md](SKILL.md)。支持本地 Skill 的客户端也可以把整个目录放进自己的技能目录，保留相对路径。无需覆盖已有配置。

> 请按 orca-keyflow 接手这个 PR。先只读核实谁还在做、哪些审查属于同一轮、当前提交有哪些有效证据。列出接下来能做的事和仍需授权的动作。先不要派单或改代码。

**给团队使用**　把[交接单](templates/handoff.md)里需要的部分放进原工单。一个人负责协调，其他人只需交付各自的结果和证据。

1. **接手前查在途任务。** 原执行者还在做就沿用。回执丢失先查状态，避免两个人同时写同一块代码。
2. **审查和 CI 可以同时进行。** 前提是版本一致、权限齐备、两者互不依赖。中途改了代码，重新核对证据覆盖范围。
3. **交付时分开说清楚。** 本地测试、CI、真机和外部服务各自验证了什么？反复出现的故障尽量补成自动回归用例。

## 开发与验证

```sh
python3 -B -m unittest discover -s tests -v
```

测试使用虚构记录，通过子进程运行真实命令。CI 覆盖 Linux 和 Windows。欢迎提交可复现的最小例子，工单和 PR 中请勿粘贴私有仓库内容、凭证或真实会话记录。

## 来源与许可

工作流设计受到 [Paul-Jeo/orca-flow](https://github.com/Paul-Jeo/orca-flow) 的启发，尤其是让审查与 CI 并行、把重复故障转化为自动检查的思路。本项目独立实现，重点在交接、审次核对和版本证据。项目与 Orca 官方无隶属关系。

[MIT License](LICENSE) · SENN-AI
