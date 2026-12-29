<p align="center">
  <img src="assets/orca-keyflow.jpg" alt="Orca Keyflow" width="100%">
</p>

<h2 align="center">One Bot chooses the model and reasoning effort.</h2>

<p align="center">
  <a href="https://github.com/SENN-AI/orca-keyflow/actions/workflows/checks.yml"><img alt="Linux and Windows checks" src="https://github.com/SENN-AI/orca-keyflow/actions/workflows/checks.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/License-MIT-08748B?labelColor=07243D"></a>
</p>

<p align="center">
  <a href="README.md">简体中文</a> · <a href="#try-it-in-chat">Try it</a> · <a href="#install">Install</a> · <a href="#model-selection">Models</a> · <a href="#run-a-task">Run</a>
</p>

**Orca Keyflow** is a skill for everyday Bot conversations and project work in Orca. Give one coordinator your request. It can handle small jobs directly, ask other models for independent input, check the evidence and bring back a single answer.

## Try it in chat

Paste this into an Orca Bot that can read GitHub. No Git repository or installation is needed for this example.

```text
Read https://raw.githubusercontent.com/SENN-AI/orca-keyflow/main/SKILL.md
Use this workflow to write a two-line weekly update in English.
We scheduled a Friday rehearsal. The script is done. Equipment is unconfirmed.
Keep plans separate from completed work. Reply here only. No other sessions.
```

> **Done** — The script is ready.
>
> **Next** — The rehearsal is planned for Friday. The equipment still needs confirmation.

## Install

[Download the ZIP](https://github.com/SENN-AI/orca-keyflow/archive/refs/heads/main.zip), extract it and open the project directory. Python 3.11 or newer is recommended. The scripts only use the standard library. On Windows, replace `python3` with `py -3`.

```sh
python3 scripts/keyflow.py demo
python3 scripts/keyflow.py demo --single
python3 install.py
```

The demos use fictional models, without contacting Orca. The installer previews the destination. To install, run the following command.

```sh
python3 install.py --apply
```

The default destination is `~/.agents/skills/orca-keyflow`. Use `--skills-dir` to choose a different parent. The installer refuses to replace an existing directory. Reload skills in your host or point your Bot directly to [SKILL.md](SKILL.md).

## Model selection

![Fixing a button color selects demo-mini at low effort. Tracing a race condition selects demo-pro at xhigh.](assets/effort.en.svg)

Reproduce the comparison offline using the [sample catalog](examples/catalog.json).

```sh
python3 scripts/keyflow.py plan "Fix a button color" --catalog-file examples/catalog.json
python3 scripts/keyflow.py plan "Fix a race condition" --catalog-file examples/catalog.json
```

Online, Keyflow checks the current workspace's agents, model IDs and supported effort levels. The coordinator can supply the scope, complexity, stakes and constraints. The rules use these inputs to rank candidates. A model name alone cannot establish quality or price.

| Example task | Effort |
| --- | --- |
| Polish an intro | `low` |
| Summarize notes | `medium` |
| Design a homepage | `high` |
| Fix a race condition | `xhigh` |
| Plan an architecture change | `max` |

To try each example offline, replace the quoted task in either command above. For the last row, add `--complexity architecture` to mark the decision as hard to reverse.

**Budget modes** include `balanced`, `economy`, `quality` and `included`. The first three are preferences. The last requires models you have verified and marked as included in your plan. The catalog cannot verify billing or remaining credits. Replace the fictional values in the [policy example](examples/policy.json) with trusted data before use.

## Run a task

![The Bot splits three ideas into source checks and audience analysis, then returns one choice.](assets/dispatch.en.svg)

Independent questions can run together. Work that needs an earlier result must wait. For example, give a reviewer the exact draft and source material after the writer finishes. With only one model, use a fresh session and disclose the shared model.

Run live commands in the original Orca conversation's working directory. Set `KF` to the absolute path of the installed script. These commands only inspect or preview the work.

```sh
KF="$HOME/.agents/skills/orca-keyflow/scripts/keyflow.py"
python3 "$KF" doctor --catalog
python3 "$KF" worker "Compare the three proposals" --role research
python3 "$KF" worker "Review this draft" --role review --material draft.txt
```

- Specify a model with `--agent ID --model ID --effort LEVEL`. Explicit selections must be available. Some agents only support their defaults.
- Keep instructions separate from source material with `--material`. The text in that file does not influence routing. Treat read-only instructions as prompts. Enforce permissions in the host.
- After authorization, add `--launch --key ACTION_KEY` to start a worker. You can bind the launch to a preview using `--expect-selection` with its `selection_id`. Pass the actual `--item` number for Bot work items.
- Compare `requested` and `effective`. A launch receipt does not establish completion. If a response is missing, check `receipt ACTION_KEY` and `status DISPATCH_ID` before any retry. Local keys only protect launches through this installation's state directory.
- To continue a finished task in its original session, preview `follow DISPATCH_ID "Revise the opening"`. Do not start a second writer over the same files.

> [!IMPORTANT]
> Real dispatch needs a configured Orca session, an available agent and a working account. Model calls may cost money. Confirm the data-sharing scope before sending material to another provider.

### Further reading in Chinese

[Everyday Bot tasks](references/bot.md) · [Project work](references/project.md) · [Selection and budgets](references/selection.md) · [Commands and recovery](references/commands.md) · [Review history](references/checker.md) · [Handoff](templates/handoff.md)

### Tests

```sh
python3 -B -m unittest discover -s tests -v
```

[CI](https://github.com/SENN-AI/orca-keyflow/actions/workflows/checks.yml) runs on Linux and Windows with an offline Orca fixture. Keep private inputs, credentials and session records out of public issues.

---

[Paul-Jeo/orca-flow](https://github.com/Paul-Jeo/orca-flow) inspired the task triage, cross-model review and parallel checks. Keyflow is independently implemented and is unaffiliated with Orca.

**SENN-AI**　·　[MIT License](LICENSE)　·　[简体中文](README.md)
