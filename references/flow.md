[Orca Keyflow](https://github.com/SENN-AI/orca-keyflow)　/　自动分工

# 一次说清楚，分步做完

## 先试一句话

> 帮我认真研究一下这个项目值不值得做，最后给我一个明确建议。

这类决策请求通常值得听两个独立意见。普通查进度、要求只在当前会话完成，或“昨天那份接着改”，分别留在当前会话处理或查原稿。判断依据是可读的语言规则。不同表述可能漏判，主控要结合上下文核实。单说“研究一下”并不授权额外用量。

没安装 Orca 也能看分工。下面这条命令只用虚构目录。

```sh
python3 scripts/keyflow.py plan "帮我认真研究一下这个项目值不值得做，最后给我一个明确建议。" --catalog-file examples/catalog.json
```

## 让 Bot 负责三步

在当前 Orca 会话中把材料单独放入 `notes.txt`，例如“读书会卖 12 张票回本，15 人感兴趣，6 人愿付订金，实际售票数未知”。下面的指令只预览。

```sh
python3 scripts/keyflow.py flow "认真分析这个项目值不值得做" --material notes.txt
```

| 步骤 | 讨论决策 | 写作和复核 |
| --- | --- | --- |
| 1 | 分析事实与缺口 | 按原材料写一稿 |
| 2 | 另一会话独立判断，不看第一份答案 | 对照原材料和第一稿查错 |
| 3 | 原会话收到双方观点，回应分歧 | 原作者收到复核意见，交修订稿 |

适用于**当前工作区的只读任务**。分工上限三步。两步计划以分析、方案、设计或写作为首步，以独立观点或复核为第二步时，自动加原作者回应。其他两到三步按预览顺序执行。实际分工以 `steps` 为准。需要写文件、新工作树、指定自定义额度快照或限制审次的任务，按[调度命令](commands.md)逐步处理。

先核对发给哪些服务、是否允许传递材料与前序结果、模型能否独立、用量及业务权限。按用户授权启动。将 `PREVIEW_ID` 换成刚才的 `selection_id`，同一操作只用一个请求键。

```sh
python3 scripts/keyflow.py flow "认真分析这个项目值不值得做" --material notes.txt --launch --key club-decision-v1 --expect-selection PREVIEW_ID
```

### 谁来接下一步

主控 Bot 保留请求键和当前 `dispatchId`。Orca 把正式的 `worker_done` 交给主控时，由主控运行下面的命令。每个事件最多启动下一步一次。把 `DISPATCH_ID` 换成该回报的实际派发编号。没有安装后台轮询服务。只跑一次命令然后关闭主控不会自动完成整条流程。

```sh
python3 scripts/keyflow.py advance club-decision-v1 --event DISPATCH_ID --output
```

- **等待中**　没有事件时用 `advance club-decision-v1` 只读查看。不要主动发消息催单。对话里已有正文但缺正式回报，保留为未确认，不自动补写完成标记。
- **已完成**　只有同一 Run、派发、Task、正式成功回报和原始材料都符合时才交给下一步。首轮快照、选择和授权范围改变时停止。最终 `completed` 时加 `--output` 才会显示各轮原文。主控核实后交一份结论。
- **已处理**　重复的旧事件返回 `already_handled`，并发争抢时只有一个请求会通过。相同父派发的 `follow` 也受本机独占标识保护。跨设备、直接调用宿主、换独立安装目录或手工清理状态不在保证范围内。
- **暂停**　默认每步限时 3600 秒。预览和启动可同时调整 `--timeout` 和 `--max-steps`。检查或收到事件时判定超时，不主动结束仍在工作的模型。回报已正式完成但来迟时，获准后在同一命令加 `--accept-late`。回报缺失、其他人续派、配置或型号变动、用量不足时先查原请求。不要自动换键、催单或补派。

使用了个人 `--config` 时每次推进都带原配置。步骤回执留在本机，接力时按原 Run 读取材料与回报，不把正文写入 Keyflow 的回执。只读是对模型的任务要求，文件和工具访问权限仍由宿主控制。

## 单独请 DeepSeek 做事

某些版本的 Orca 只列出 Kimi 入口，模型要进入聊天才能看见。以下可选功能在本机 macOS 的 Orca 1.4.326 上测试，需要 Node.js、Orca 随附的本地会话客户端、已配置 DeepSeek 的 Kimi 和 Orca 提供的 CLI 绝对路径。其他版本或系统缺少依赖、型号或档位时停止。它开的是普通本机聊天，不具备受监管 Worker 的派发编号、事项绑定或接力能力。

```sh
python3 scripts/keyflow.py worker "整理会议纪要" --role write --material notes.txt --deepseek
python3 scripts/keyflow.py worker "请用 DeepSeek V4 Pro max 复核周报" --material notes.txt
```

预览列出**候选**。第一条让 Keyflow 在 Flash 和 Pro 候选中选档，第二条保留点名。确认可用范围和费用后，用原参数、原预览编号提交。

```sh
python3 scripts/keyflow.py worker "整理会议纪要" --role write --material notes.txt --deepseek --launch --key notes-draft-v1 --expect-selection PREVIEW_ID
python3 scripts/keyflow.py chat-result notes-draft-v1 --output --usage
```

发送前只对这次新建的空会话检查并设置型号、档位，不改全局配置。完成时核对原请求、独占回合和实际提交选项。回报可能需要等待，`waiting` 时只能继续查同一个 `chat-result`。失败或不确定时先看原聊天，不会自动重发。未提交成功的空白聊天可能留在 Orca 中。

## 用量和费用

```sh
python3 scripts/keyflow.py cost notes-draft-v1
python3 scripts/keyflow.py cost notes-draft-v1 club-decision-v1 --prices prices.local.json
```

对受监管的工作流程，按实际请求号去重，包含已经启动的步骤。对上述独立 Kimi 聊天，`cost` 或 `chat-result --usage` 只读取与该次提交匹配的本机单回合用量。按整轮计算，不再叠加每一步的记录。未标明用量、失败或多轮难以归属时显示未知。

以下是**虚构单价**，单位为每百万 token。只填写服务商已确认的币种、适用时段和单价。账单中的 `charges` 按实际 `requestId` 填写，在本机保留，不要提交凭证或账单。

```json
{
  "currency": "CNY",
  "rates": {
    "deepseek-flash": {
      "inputOther": 2, "inputCacheRead": 0.1,
      "inputCacheCreation": 2, "output": 8
    }
  },
  "charges": { "REQUEST_ID_FROM_BILL": "0.024" }
}
```

`provided_bill` 是你提供的账单金额，优先于按费率算出的 `estimate`。只要有一笔未知，总金额就留空。单价不会自动联网更新。步数上限不等于金额上限，零额外费用请先[配置已核准的套餐范围](selection.md)。
