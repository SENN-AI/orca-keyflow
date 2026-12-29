# 调度命令与恢复

日常用户可以只说需求。下面的命令给主控和维护者使用。脚本仅依赖 Python 标准库。示例从仓库根目录运行。真实 Orca 调用要保留目标对话的工作目录，将脚本改成其实际绝对路径。Windows 可将 `python3` 换成 `py -3`。

## 从预览开始

```sh
python3 scripts/keyflow.py demo
python3 scripts/keyflow.py demo --single
python3 scripts/keyflow.py plan "整理周报并独立复核" --agents codex,antigravity,kimi
python3 scripts/keyflow.py plan "设计首页，修复代码并验收" --mode project --agents codex
```

`demo` 和 `plan --agents` 不调用 Orca。建议由关键词和角色映射生成，由主控结合上下文判断，关键词不能提供权限隔离。计划中的步骤尚未运行。`direct` 留主会话，`boundary` 暂停敏感动作，`staged` 逐步验收，`single` 为单一执行者，`parallel` 为显式指定的独立视角。

以下调用需要当前 Orca 会话。选择器必须指向本机工作区。若 `current` 找不到，先核实当前工作目录，或用 `--worktree` 指定 Orca 已有的精确选择器，例如 `folder:<id>`。不要为了试用新建 Git 仓库。

```sh
python3 scripts/keyflow.py doctor
python3 scripts/keyflow.py plan "按周整理会议纪要"
python3 scripts/keyflow.py worker "写一份会议简报" --mode bot --role write
python3 scripts/keyflow.py worker "对比两套布局" --parallel research,design
```

## 模型和角色

在线规划和新派单默认从工作区目录自动选择型号与强度。起草、设计、工程、讨论和复核分别考虑执行器专长。见[自动选模与额度说明](selection.md)。**kimi 只是执行入口，实际模型由本机配置决定。** 无目录的入口不会收到虚构的型号参数。

可用角色为 `research`、`write`、`design`、`plan`、`code`、`verify`、`review`、`discuss`。复核或讨论时用 `--author codex` 标记原执行器，自动选择时优先错开。不同执行器仍可能共用同一底层模型。只有一个时另开会话，并说明同源限制。

可选个人映射见[配置示例](../examples/config.json)。只写你要固定的角色。选型优先级依次为明确命令行选择、用户指令点名、当前场景、通用 roles、自动选择。预算与允许范围始终有效。默认读用户主目录下的 `.config/orca-keyflow/config.json`。用 `--config` 指定其他受信文件，不读取未授权项目里的配置。角色映射只放 agent 和可选的 model、effort，单独的 policy 配置预算等约束。不放密钥。示例中的 ID 须换成你的实际目录值。

```json
{"roles":{"review":{"agent":"codex","model":"your-model-id","effort":"high"}}}
```

`doctor --catalog` 列出本机模型目录并核对已固定的型号。单次指定用 `--agent`、`--model`、`--effort`。指定档位必须指定模型，指定模型必须指定执行器。真实 worker 预览和启动均检查显式型号。执行器不支持选模时，仅在用户接受本机默认的情况下省略型号和档位。不能用默认值替代用户的明确选择。

## 实际派发

`worker` 和 `follow` 不加 `--launch` 都是预览。实际派发需有用户授权并附 `--launch --key 唯一动作标识`，可能消耗模型额度。先核实材料允许给所选服务商。以下是可改写的调用格式，事项号和 ID 必须来自自己的会话。不要照搬示例发真实任务。

```sh
python3 scripts/keyflow.py worker "依据给定材料整理周报" --mode bot --role write --item 18 --launch --key team-18-draft-v1
python3 scripts/keyflow.py worker "对照材料核对日期与遗漏" --material draft.txt --mode bot --role review --author kimi --item 18 --launch --key team-18-review-v1
python3 scripts/keyflow.py status DISPATCH_ID
python3 scripts/keyflow.py receipt team-18-draft-v1
python3 scripts/keyflow.py follow DISPATCH_ID "将第一段缩成两句" --item 18 --launch --key team-18-shorten-v2
```

- Bot 中传原事项编号，普通对话省略 `--item`。任务可改为 `--input 文件` 或 `--input -` 从标准输入读取 UTF-8，便于传多行材料。子进程通过标准输入接收内容。
- `--parallel research,design` 只用于同一材料上的 2 至 3 个独立只读视角。不要并行启动写稿和对该稿的复核。尚无 Run 时先确认首个启动，再将其余任务放进同一个 Run。部分失败逐个核对，不整批重发。等待原生回报，不轮询。
- 默认为只读提示。获准修改本地内容时，用单一 `--role code`、`design` 或 `write` 加 `--write-scope` 写清允许的文件。**提示不能代替沙箱。** 写任务开始前还需核对当前写入者、未提交改动和宿主权限。
- 需要新工作树时使用 `--mode project --role code --write-scope src/editor.py --worktree new-top-level --repo id:REPO_ID --name edit-fix`。仅指定特殊起点时加 `--base`。新树可能执行仓库的已批准初始化操作，先核实项目设置。不会主动执行提交、推送或清理。
- `follow` 只续当前 Run 中成功结束且没有后继的派发，不换模型。进行中的补充通过 Orca 原生消息指向原执行者。需要盲审就使用新会话。

## 两个模型怎样讨论

例如，主控想做一场长直播，用户要求找另一个模型独立判断。先只给共同条件，不给主控答案。下例不启动任何执行者。

```sh
python3 scripts/keyflow.py plan "请独立思考首场直播做 20 分钟还是 60 分钟，只有两人值班" --author codex --agents codex,antigravity
python3 scripts/keyflow.py worker "首场直播做 20 分钟还是 60 分钟，只有两人值班" --role discuss --author codex
```

脚本能识别常见点名句式。用户指定时要核对结果，复杂句式用明确参数。授权后按上一节执行首轮。等到原派发成功结束，主控提出能区分方案的反例。例如，对方选了 60 分钟，再向原执行者提出“设备只能借到 45 分钟，含调试时间，你会改选哪种，为什么”。用 `follow` 加真实派发 ID 和本轮独立请求键。主控核对回应和真实条件后交一份定案。没有实际续派回执时只能说收到了独立意见。

## 派审前检查已有轮次

如果有明确上限和可核实的历史，按[审次核对](checker.md)准备快照。这条示例只预览，不派发。

```sh
python3 scripts/keyflow.py worker "核对第三稿中的日期" --role review --review-history examples/room.txt --change "demo/notes#18" --head rev-c --limit 2 --complete
```

使用上述参数后，启动时重新读取历史。记录不明、超限、有在途审查或本版本已出报告时停止。将 `room.txt` 换成 `limit.txt` 可查看拦截结果。版本需要能在提供的材料里找到，复核者须先核实版本。脚本不会自动更新快照或从原系统补齐历史。未提供这组参数时不执行次数检查。项目有上限时主控仍需在所有入口遵守同一规则。

## 中断与重复保护

同一个已授权动作用同一稳定键，包含项目或 Bot、事项、步骤和版本。不要使用时间戳或会话 ID 规避去重。启动前独占创建本机标识。默认在用户主目录的 `.local/state/orca-keyflow`，设有 `XDG_STATE_HOME` 时使用该目录下的 `orca-keyflow`。不保存任务正文。预览不写标识。

`receipt` 读取本机启动摘要，`status` 读取 Orca 当前状态。实际回执中的 effective 是启动设置，不代表任务完成。退出码 0 仅表示本命令完成，非零时检查错误、原事项、Run、请求与派发 ID。原 CLI 返回的失败阶段和可识别请求编号会保留。标识为 uncertain、缺失、损坏或中断时都不要据此认定没有执行。确认未启动后才能按原生恢复指引进行新尝试，保留原证据。不要自动清除标识。

本机键无法阻止不同机器、不同键或直接调用 Orca 的重复工作。所有入口都要先查原事项。没有 Python 时，主控可按本机 Orca 指南直接使用 `orchestration worker-start`、`worker-show`、`send`，沿用真实 `--item` 和完整回执。没有脚本时不具备本机键保护。远端服务器、特殊启动参数和调度恢复请使用宿主提供的当前版本指南。
