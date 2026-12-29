[Orca Keyflow](https://github.com/SENN-AI/orca-keyflow)　/　工具手册　01

# 自动选模与思考强度

主控决定要不要分工，Keyflow 给每个环节选执行器、型号和思考强度，Orca 负责启动和记录。查进度或简单问答可以留在当前会话。

[离线对照](#离线对照) · [本机目录](#查看本机目录) · [判断依据](#判断依据) · [预算与额度](#预算与额度) · [核实启动](#核实启动)

## 离线对照

下面演示明确要求分工后，任务范围如何影响模型选择。下表使用[虚构目录](../examples/catalog.json)，第三行还套用了[示例策略](../examples/policy.json)。

| 任务 | 模型 | 档位 | 选择依据 |
| --- | --- | --- | --- |
| 改按钮颜色 | `demo-mini` | `low` | 局部修改 |
| 排查跨模块并发故障 | `demo-pro` | `xhigh` | 需要追踪多个模块间的执行顺序 |
| 设计首页，限定套餐内 | `demo-pro` | `high` | 示例里的视觉模型按量计费，已排除 |

在解压目录内运行，三条命令都不会联系 Orca。

```sh
python3 scripts/keyflow.py plan "修复一个按钮的颜色" --role code --catalog-file examples/catalog.json
python3 scripts/keyflow.py plan "修复多个模块的复杂并发故障" --catalog-file examples/catalog.json
python3 scripts/keyflow.py plan "设计首页" --catalog-file examples/catalog.json --config examples/policy.json --budget included
```

`--agents` 只提供执行器名单，适合看角色分工。要复现具体选型，请用 `--catalog-file`。

## 查看本机目录

命令里的脚本改成安装位置的绝对路径，工作目录留在目标会话。读取目录时部分服务商可能建立临时发现会话。目录中不传任务正文，也不读取账号密钥。

```sh
python3 scripts/keyflow.py doctor --catalog
python3 scripts/keyflow.py plan "帮我润色一段话"
python3 scripts/keyflow.py plan "整理会议纪要，再找另一个模型独立核对"
python3 scripts/keyflow.py worker "请用 Gemini 4 Neon xhigh 独立思考一下"
python3 scripts/keyflow.py worker "将材料缩成三句话" --role write --material notes.txt
```

以上均不派单。`notes.txt` 请换成你的材料文件。普通任务的 `plan` 直接返回 `direct`，不会联系 Orca。指定 `--role` 可明确预览分工。需要选模时命令会自行读取目录，不用先运行 `doctor`。需要离线复盘时，可将 `doctor --catalog` 的 JSON 保存为私有 UTF-8 文件，交给 `plan --catalog-file`。真实启动不接受离线快照。

| 目录状态 | 如何处理 |
| --- | --- |
| `listed` | 从实际列出的型号与档位选择。未列档位时不虚构参数 |
| `default_only` | 已安装但没有可选目录。只在低风险、只读的整理、资料和常规核对中考虑。模型和档位显示未知 |
| `unavailable` | 目录报错或返回空清单，退出自动选择。不能据此判断账号原因 |

> [!NOTE]
> **执行器是入口，模型是实际做事的一方。** 例如 Kimi 入口可能连接其他模型。只支持默认启动的 Worker 无法承诺某个型号。需要点名 DeepSeek 时，可在兼容版本上使用[可选的 Kimi 聊天](flow.md)，先在新空白聊天核实选项，再在原回合核对。Keyflow 不会切换你的账号或修改全局模型。

## 判断依据

### 第一步 · 区分指令与正文

将任务指令交给 `--input`，用 `--material` 单独附上待处理正文。材料会交给获准执行的模型，但不会用于选择模型。纪要里出现“部署”或“用某型号”不会改变这次分工。含敏感材料先核实处理范围。

### 第二步 · 判断难度和影响

主控可以结合上下文补充 `--role`、`--importance` 和 `--complexity`。用户只说“再改一下”，但前文涉及全局架构时，要保留真实的影响范围。

| 目标档位 | 适合什么任务 |
| --- | --- |
| `low` | 改色、润色、缩句、修正错字 |
| `medium` | 会议纪要、单点错误、已有测试 |
| `high` | 视觉交互、常规实现、调研分析、独立复核 |
| `xhigh` | 跨模块故障、复杂推理、高影响决策、核心架构重构 |
| `max` | 重大或难回退的架构取舍，或用户明确指定 |

`target` 是目标强度，`effort` 是实际请求。自动选型会寻找支持的相近档位，并提示差异。复杂或高影响任务自动选档至少为 `high`。`ultra` 和 `persistent` 只允许明确指定。

### 第三步 · 选出符合条件的型号

- **点名优先。** 支持“请用 Gemini 4 Neon xhigh …”等常见句式。复杂组合由主控拆成单个角色，传入 `--agent ID --model ID --effort 档位`。只给执行器时在该入口内选择。型号、档位或预算不满足时停止，不暗换。
- **过滤再排序。** 排除不可用、额度耗尽、冷却中和超出允许范围的候选。再比较角色专长、模型类别、可选档位、费用与余额。名称中的 mini、flash、pro 只是能力估计，不能证明实际能力或价格。
- **复核尽量错开。** 传入原执行器 `--author` 和已知的 `--author-model`。查看 `independence`，判断是否可能同源。模型家族由配置或名称估计，不能据此证明服务商独立。

### 第四步 · 必要时重新评估

复测仍失败或证据冲突时，重评可提高一档，也可用 `--escalate`。常规升级到 `xhigh` 为止，不会自动重发任务。要换模型时，核实原任务结束、授权与可继续的范围，附上原证据再开新会话。`follow` 只会延续原会话。

## 预算与额度

预算决定谁有资格接任务。完成后的统计见[用量和费用](flow.md#用量和费用)。不会把档位标签当成收费金额。

| 策略 | 适用情况 |
| --- | --- |
| `balanced` | 默认策略，综合任务适配、能力和用量偏好 |
| `economy` | 希望节省额度，优先考虑低成本选项 |
| `quality` | 优先质量，适当提高目标档位 |
| `included` | 只允许已核实并标为套餐内的选项 |

> [!IMPORTANT]
> 前三种策略都无法保证费用上限。明确要求零额外费用时使用 `--budget included`。配置文件里已指定 `included` 时，命令行不能放宽。没有可信的套餐标记就会停止。

### 个人偏好

把 [policy 示例](../examples/policy.json) 和[角色映射](../examples/config.json)写入同一 JSON 对象，默认保存在 `~/.config/orca-keyflow/config.json`。也可用 `--config` 指向受信文件。示例里的型号、费用和余额都是虚构数据，使用前请替换。不要在配置中写入密钥。

- `policy.allowed_agents` 指定可选执行器。空列表禁用全部。名单只限制范围，不能替代材料和费用授权。
- `policy.budget` 从上表选择一种策略。
- `policy.profiles` 按执行器 ID 或 `执行器ID:模型ID` 设置。入口级的禁用、用尽或冷却限制不能由某个型号解除。

<details>
<summary><strong>展开查看 profiles 字段</strong></summary>

| 字段 | 可用值 |
| --- | --- |
| `roles` | 擅长的[角色列表](commands.md#选择角色) |
| `tier` | `light`、`general`、`strong` |
| `family` | 模型家族标识 |
| `cost` | `included`、`low`、`standard`、`premium`、`unknown` |
| `enabled` | `true` 或 `false` |
| `quota` | 剩余百分比，0 至 100 的整数 |
| `cooldown_until` | 冷却结束时间，UTC Unix 秒 |

</details>

### 可选的额度快照

Orca 模型清单通常没有实时账单、余额和订阅权益。缺少数据时显示 `unknown`。剩余额度低至 10% 会降低优先级，归零后排除。

已授权的用量工具可以更新 `~/.config/orca-keyflow/resources.json` 或 `--resources` 指向的文件。快照只能收紧已有策略。Keyflow 每次重新读取，不访问账单、不写回余额，也不拦截服务商扣费。

以下为格式示例。将两个占位时间替换成真实的 UTC Unix 秒。文件过期或损坏会停止选模。

```json
{
  "valid_until": 1800000000,
  "profiles": {
    "demo": { "quota": 8 },
    "demo:large": { "cooldown_until": 1799999000 }
  }
}
```

## 核实启动

在[调度命令](commands.md)中使用稳定请求键和 `--launch`。可以把 worker 预览输出的 `selection_id` 传给 `--expect-selection`。角色、执行器、型号、档位或费用类别变化时会停止。指纹不覆盖任务正文和权限范围，主控仍须核实这两项。

| 证据 | 能说明什么 |
| --- | --- |
| `decision` | 选择理由、建议强度和已知限制 |
| `requested` | 主控实际请求的执行器、型号和档位 |
| `effective` | Orca 在启动时确认的设置 |
| 实际回复或 `worker_done` | 执行者交付了哪些结果 |

计费看服务商记录。回执不明、参数不符或进程仍在运行时，先查证，不能自动切换重发。

---

[← 日常 Bot](bot.md)　·　[项目研发](project.md)　·　[调度命令 →](commands.md)
