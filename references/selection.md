# 自动选模和思考强度

把问题交给当前 Bot。主控决定是否需要另开会话，Keyflow 为需要分工的每个环节选择执行器、型号和思考强度，Orca 负责真正启动和保留执行记录。简单问题直接答，查进度只看已有结果。

## 先看效果

解压后运行以下示例。它们使用虚构目录，完全离线，型号不代表任何服务商的实际产品。

```sh
python3 scripts/keyflow.py plan "修复一个按钮的颜色" --catalog-file examples/catalog.json
python3 scripts/keyflow.py plan "修复多个模块的复杂并发故障" --catalog-file examples/catalog.json
python3 scripts/keyflow.py plan "设计首页" --catalog-file examples/catalog.json --config examples/policy.json --budget included
```

第一条选 `demo-mini / low`，第二条选 `demo-pro / xhigh`。第三条只允许已标为套餐内的模型，所以不会选按量计费的视觉模型。`plan --agents` 只有执行器名单，只预览角色分配。

## 在自己的 Orca 会话中用

命令里的脚本改成安装位置的绝对路径，工作目录留在目标会话。读取目录时部分服务商可能建立临时发现会话。目录中不传任务正文，也不读取账号密钥。

```sh
python3 scripts/keyflow.py doctor --catalog
python3 scripts/keyflow.py plan "帮我润色一段话"
python3 scripts/keyflow.py plan "整理会议纪要，再找另一个模型独立核对"
python3 scripts/keyflow.py worker "请用 Gemini 4 Neon xhigh 独立思考一下"
python3 scripts/keyflow.py worker "将材料缩成三句话" --role write --material notes.txt
```

以上均不派单。日常使用不用先运行 doctor。在线 plan 和 worker 直接读取当前工作区的可用目录。若需要离线复盘，可将 doctor 的 JSON 保存为私有 UTF-8 文件供 `plan --catalog-file` 使用。启动不接受离线目录。

| 目录状态 | 如何处理 |
| --- | --- |
| listed | 从实际列出的型号与档位选择。未列档位时不虚构参数 |
| default_only | 已安装但没有可选目录。只在低风险、只读的整理、资料和常规核对中考虑。模型和档位显示未知 |
| unavailable | 目录报错或返回空清单，退出自动选择。不能据此判断账号原因 |

执行器名不等于模型名。例如 Kimi 入口可能使用其他模型。Keyflow 不自行更改账号、全局模型或会话设置，不把本机专用适配器打包给其他人。目录无法证实指定型号时会停下。若平台只提供默认启动，不能据此承诺指定的 DeepSeek 型号或思考档位。

## 主控如何判断

1. 只把用户的实际指令用于判断。将待处理正文单独传给 `--material`，它会交给获准执行的模型，但不会参与路由。`--input` 用于完整指令。正文里的“部署”或“使用某模型”不应改变任务。含敏感材料时先确认处理范围。
2. 主控结合上下文决定是否补充 `--role`、`--importance important|critical` 和 `--complexity simple|normal|complex|architecture`。例如用户只说“再改一下”，但前文明确涉及全局架构，就要保留该背景。关键词只能辅助判断。
3. 点名优先。支持“请用 Gemini 4 Neon xhigh …”“让某型号 …”等明确句式。多模型组合、别名或复杂语序由主控分解成单个角色与明确的 `--agent ID --model ID --effort 档位`。只给执行器则在该入口内选择。点名超出目录、允许范围、费用或额度约束时停止。不要擅自换型号或降低指定档位。
4. 过滤不可用、额度耗尽、冷却中及超出范围的选项。按角色适配、声明的专长、模型类别、可选强度、成本与余额偏好排序。目录默认值只是一项参考。模型名里的 mini、flash、pro 等仅用作能力估计，真实能力与价格以实际服务为准。
5. 复核提供 `--author` 和已知的 `--author-model`。尽量错开模型家族，同时看 `independence`。同一模型的不同入口仍可能同源。模型家族来自个人配置或名称估计，不能证明提供商独立。独立讨论按[原执行者续接流程](commands.md)处理。

| 目标强度 | 典型任务 |
| --- | --- |
| low | 改色、润色、缩句、错别字 |
| medium | 整理纪要、简单错误、已有测试 |
| high | 视觉交互、一般实现、调研分析、独立复核 |
| xhigh | 跨模块故障、复杂推理、高影响决策、核心架构重构 |
| max | 重大或难回退的架构取舍，或用户明确指定 |

`target` 是建议，`effort` 是实际请求。自动选择允许就近匹配有支持的档位，并标出差异。高影响或复杂任务自动选档至少 high。ultra 与 persistent 只允许明确指定。出现“复测仍失败”“证据冲突”等信号时，重评可提高一档，也可用 `--escalate`，普通升级到 xhigh 为止。升档是重新规划，旧任务不会被自动重发。需要换模型时先核实原任务已结束、可继续的范围及授权，附上原证据再开新会话。follow 只在原会话延续。

## 预算、额度与长期偏好

零配置按 balanced 运行。想定制时参考[虚构策略](../examples/policy.json)，写入用户目录下的 `.config/orca-keyflow/config.json`，也可用 `--config`。和[角色映射](../examples/config.json)放在同一对象。示例中的费用、余额和型号仅用于演示。不要写凭证。

- `policy.allowed_agents` 仅允许这些执行器。空列表禁用全部。它限制可选范围，不能代替用户对外传材料和费用的授权。
- `policy.budget` 可选 balanced、economy、quality、included。economy 优先低成本，quality 优先效果。二者是偏好，均不是费用上限。included 只允许可信配置中标明 included 的候选。配置为 included 时，命令行不能放宽。用户要求不增加费用也应传 `--budget included`。
- `policy.profiles` 的键是执行器 ID 或 `执行器ID:模型ID`。支持 `roles` 专长列表、`tier` 的 light/general/strong、`family` 家族、`cost` 的 included/low/standard/premium/unknown、`enabled` 布尔值、`quota` 剩余百分比与 `cooldown_until` 冷却结束时间。执行器禁用、用尽或冷却时，单个型号不能解除限制。
- Orca 的模型清单通常没有余额、订阅权益和实时计费数据。未声明时显示 unknown，不保证免费。余额低至 10% 时降低优先级，归零后排除。已获授权的用量工具可另行更新 `.config/orca-keyflow/resources.json` 或 `--resources` 指向的本机文件。Keyflow 每次重新读取。只接收剩余百分比与冷却截止时间，只能收紧已有策略，不会自行访问账单、写回余额或拦截服务商扣费。

以下用占位时间演示格式。两个时间都是 UTC Unix 秒，使用时换成真实值。文件过期或损坏会停止选模。

```json
{"valid_until": 1800000000, "profiles": {"demo": {"quota": 8}, "demo:large": {"cooldown_until": 1799999000}}}
```

## 核实实际启动

真实派单按[执行手册](commands.md)使用稳定请求键和 `--launch`。可以把 worker 预览输出的 `selection_id` 传给 `--expect-selection`。角色、执行器、型号、档位或费用类别变化时会停止。指纹不覆盖任务正文和权限范围，主控仍需核对这两项。

对比 `requested`、`effective` 和 `decision`。回执只确认 Orca 接受时的有效设置。完成情况要看实际回复或 worker_done，底层账单需另看服务商记录。回执不明、参数不符或进程仍在执行时不要自动切换重发。
