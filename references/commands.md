[Orca Keyflow](https://github.com/SENN-AI/orca-keyflow)　/　工具手册　02

# 调度命令与恢复

日常使用直接说需求就行。这份手册给需要操作 Orca 的主控和维护者。核心命令只依赖 Python 标准库，Windows 可将 `python3` 换成 `py -3`。

[预览](#先预览) · [选择角色](#选择角色) · [派单](#真实派单) · [续接](#续接和讨论) · [检查审次](#派审前检查已有轮次) · [恢复](#中断后先查证)

要做“先写再审，交回原作者改”或“各自判断，再交叉质疑”，直接看[只读接力、DeepSeek 聊天和费用](flow.md)。`worker` 仍负责单项工作，`flow` 需要单独预览和授权。

## 先预览

普通任务直接在当前对话完成，连 `plan` 都可以省去。以下是独立用法，挑需要的一条即可。`plan` 初步判断能直接处理、只查进度、接着旧稿或须核实权限时，不联系 Orca。明确想看单步委派的型号和档位时用 `--role` 或 `worker`。`doctor --catalog` 只用于检查环境。

**离线试用**　在仓库根目录运行，不会联系 Orca 或模型。

```sh
python3 scripts/keyflow.py demo
python3 scripts/keyflow.py demo --single
python3 scripts/keyflow.py plan "整理周报并独立复核" --agents codex,antigravity,kimi
python3 scripts/keyflow.py plan "修复并发故障" --catalog-file examples/catalog.json
```

**本机预览**　在目标 Orca 会话的工作目录运行。下面用相对路径表示脚本位置。如果脚本装在别处，请换成实际绝对路径，保留原工作目录。

```sh
python3 scripts/keyflow.py doctor --catalog
python3 scripts/keyflow.py plan "按周整理会议纪要"
python3 scripts/keyflow.py worker "写一份会议简报" --mode bot --role write
python3 scripts/keyflow.py worker "对比两套布局" --parallel research,design
```

`current` 找不到时先核实当前目录。也可以用 `--worktree` 指定 Orca 已有的精确选择器，例如 `folder:<id>`。试用不需要新建 Git 仓库。

### 读懂 route

| 结果 | 现在该做什么 |
| --- | --- |
| `direct` | 留在主会话处理。 |
| `boundary` | 暂停敏感操作，先核实授权与范围。 |
| `single` | 计划交给一位执行者。 |
| `staged` | 前后步骤有依赖，按 `--role` 每次派一个环节，验收后再继续。 |
| `parallel` | 指定 2 至 3 个独立的只读视角。 |

以上只说明分工建议。实际要结合上下文核对，关键词不能隔离权限。

## 选择角色

| 要交付什么 | 参数 |
| --- | --- |
| 核实资料、整理文稿 | `research`、`write` |
| 方案、第二意见 | `plan`、`discuss` |
| 视觉交互、工程实现 | `design`、`code` |
| 验收、独立复核 | `verify`、`review` |

复核或讨论时用 `--author codex` 标记原执行器。知道实际型号时再传 `--author-model`。不同执行器仍可能使用同一模型。只有一个模型时另开会话并说明同源限制。

默认按当前工作区的目录自动选择。完整命令行指定、用户点名、场景映射、通用角色映射、自动选型依次生效。预算与允许范围始终有效。[查看选模与额度规则 →](selection.md)

<details>
<summary><strong>固定某个角色使用的模型</strong></summary>

参考[配置示例](../examples/config.json)，只写要固定的角色。默认配置在用户主目录下的 `.config/orca-keyflow/config.json`。用 `--config` 指定其他受信文件。不要使用未经核实的项目配置，也不要在配置中写入密钥。

```json
{
  "roles": {
    "review": { "agent": "codex", "model": "your-model-id", "effort": "high" }
  }
}
```

将占位 ID 换成本机实际值。用 `doctor --catalog` 检查目录和已固定的型号。单次指定用 `--agent`、`--model`、`--effort`。指定档位须同时指定型号，指定型号须同时指定执行器。只支持默认启动的执行器无法确认指定型号，不能替用户降档。

</details>

## 真实派单

> [!WARNING]
> 下方带 `--launch` 的命令会提交工作，可能消耗额度。先核实授权、服务商可见范围和原任务状态。不要直接使用示例事项编号或请求键。

以 Bot 事项 18 的周报为例。把原纪要放在 `notes.txt`，先看分工，再按实际授权启动。

```sh
python3 scripts/keyflow.py worker "整理周报" --material notes.txt --role write --item 18
```

```sh
python3 scripts/keyflow.py worker "整理周报" --material notes.txt --role write --item 18 --launch --key team-18-draft-v1
```

等原作者返回后，把原材料和经过确认的那一版草稿放进 `review.txt`，再独立复核。下例假设原作者通过 `kimi` 执行，实际用谁要看回执。

```sh
python3 scripts/keyflow.py worker "核对日期与遗漏" --material review.txt --role review --author kimi --item 18 --launch --key team-18-review-v1
```

- **事项**　Bot 任务沿用原编号，普通聊天省略 `--item`。
- **材料**　`--material` 单独附上参考资料。`--input 文件` 或 `--input -` 从 UTF-8 文件或标准输入读取任务指令。子进程通过标准输入接收任务。
- **选模**　若授权以预览为准，用 `--expect-selection` 传入这次 worker 预览中的 `selection_id`。执行者、型号、档位或费用类别变化时停止。
- **并行**　只在没有依赖时用 `--parallel research,design`。没有 Run 时先确认首个启动，再把剩余任务放入同一 Run。部分失败逐个核对，勿整批重发。等原生回报，不轮询。

<details>
<summary><strong>项目写入与新工作树</strong></summary>

默认只在提示中要求只读。文件权限需要宿主保障。获准写文件时，用单一 `--role code`、`design` 或 `write` 加 `--write-scope` 指定范围。先核实在途写入者和未提交改动。

确实需要独立工作树时，可以在预览命令中使用以下参数组合。

```text
--mode project --role code --write-scope src/editor.py
--worktree new-top-level --repo id:REPO_ID --name edit-fix
```

仅指定特殊起点时加 `--base`。新工作树可能执行项目已配置的初始化操作，先核实设置。脚本不会主动提交、推送或清理。

</details>

## 续接和讨论

`follow` 只续当前 Run 中成功结束且没有后继的派发，沿用原模型。进行中只有确实需要变更任务时才补充。查进度、补回执均不向原执行者发消息，避免恰好在结束后触发新的派发。需要盲审则另开干净会话。

```sh
python3 scripts/keyflow.py follow DISPATCH_ID "把第一段缩成两句" --item 18
```

上面只预览。确需续接时，用真实派发 ID 并追加 `--launch --key team-18-shorten-v2`。同一动作沿用同一请求键。

### 请两个模型讨论一次

1. **各想一遍。** 主控先独立判断，给另一位模型相同的条件，暂不透露自己的倾向。
2. **提出反例。** 若对方建议直播 60 分钟，就把“设备只能借 45 分钟，含调试”交回原模型，问它如何修正。
3. **核实结论。** 等实际续派回报，再根据条件给用户一个建议。只收到首轮意见时不要声称已讨论过。

```sh
python3 scripts/keyflow.py worker "首播做 20 分钟还是 60 分钟？只有两人值班。" --role discuss --author codex
```

## 派审前检查已有轮次

有明确上限和可核实的历史时，按[审次核对](checker.md)准备快照。下面只预览。

```sh
python3 scripts/keyflow.py worker "核对第三稿中的日期" --role review --review-history examples/room.txt --change "demo/notes#18" --head rev-c --limit 2 --complete
```

把 `room.txt` 换成 `limit.txt` 可看拦截结果。带上这组参数时，启动前会重新读取历史。记录不明、超限、有在途审查或本版已有报告时停止。

复核者还须核实材料中的实际版本。脚本不会自动更新快照或补齐历史。不提供这组参数就不会自动检查次数，主控仍须遵守项目约定。

## 中断后先查证

```sh
python3 scripts/keyflow.py receipt team-18-draft-v1
python3 scripts/keyflow.py status DISPATCH_ID
```

| 你手上有什么 | 先查哪里 |
| --- | --- |
| 稳定请求键 | `receipt` 查看本机启动摘要，找原派发 ID。 |
| 派发 ID | `status` 核对 Orca 当前状态和后继派发。 |
| 空回执、状态矛盾或 `uncertain` | 查原事项、Run、请求 ID 和失败阶段。未确认之前不要重发。 |

`effective` 记录启动设置。完成与否看原执行者回报。命令退出码 0 只表示当前命令成功，非零时保留可识别的原始请求编号和失败阶段。

请求键建议包含项目或 Bot、事项、步骤和版本。不要用时间戳或会话编号绕过去重。启动前独占创建本机标识，预览不写入。标识缺失、损坏或中断都不能证明任务未执行。核实未启动后才能按原生恢复指引处理，保留原证据。

<details>
<summary>本机存储与其他入口</summary>

默认位置为 `~/.local/state/orca-keyflow`。设置了 `XDG_STATE_HOME` 时使用它下面的 `orca-keyflow`。摘要不保存任务正文。本机键无法阻止跨设备、换键或直接使用 Orca 时的重复工作。

没有 Python 时，主控可按本机指南使用原生 `orchestration worker-start`、`worker-show` 和 `send`。沿用真实事项编号和完整回执，原生入口没有脚本提供的本机键保护。远端服务器与特殊启动参数遵循宿主当前版本文档。

</details>

---

[← 自动选模](selection.md)　·　[审次核对 →](checker.md)　·　[交接单](../templates/handoff.md)
