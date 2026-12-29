<p align="center">
  <img src="assets/orca-keyflow.jpg" alt="Orca Keyflow" width="100%">
</p>

<h2 align="center">Tell one Bot what you need. It coordinates the work.</h2>

<p align="center">
  <a href="https://github.com/SENN-AI/orca-keyflow/actions/workflows/checks.yml"><img alt="Linux and Windows checks" src="https://github.com/SENN-AI/orca-keyflow/actions/workflows/checks.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/License-MIT-08748B?labelColor=07243D"></a>
</p>

<p align="center">
  <a href="README.md">简体中文</a> · <a href="#try-it-in-chat">Try it</a> · <a href="#install">Install</a> · <a href="#model-selection">Models</a> · <a href="#run-a-task">Run</a>
</p>

**Your Bot handles everyday work in the current chat.** When a second opinion would help, Orca Keyflow coordinates other models within your permissions and budget. On hosts with automatic skill discovery, just describe the task.

| You say | Your Bot does |
| --- | --- |
| “Write a two-line update.” | Drafts it here without checking the model catalog. |
| “Are you sure?” | Checks the dates and numbers against the source. |
| “Ask another model to review that update.” | Sends one reviewer the existing draft and original notes once authorized. |

### Where it helps

- **Everyday work.** Handle a quick edit in chat. Check that a weekly update separates plans from completed work.
- **Content and decisions.** Ask for one recommendation from three ideas. One model can check the facts while another considers the audience.
- **Software projects.** Use less reasoning for a button color change. Give a hard-to-reproduce bug more attention and check the fix against the original failure.
- **Ongoing work.** Ask to continue draft three. The Bot looks for that version and its history. A progress check doesn't restart work.

**For a second opinion, ask for one explicitly.** “Think carefully” may keep the task in the current chat. With only one model, the Bot can use a fresh session for a second pass.

You decide which materials can be shared, what you can spend and whether anything goes out. An extra review can use more credits and still miss mistakes.

## Try it in chat

Paste this into an Orca Bot that can read GitHub. This exercise stays in one chat and needs no installation or code.

```text
Read the skill below. Try it in this chat only.
https://raw.githubusercontent.com/SENN-AI/orca-keyflow/main/SKILL.md
Write a two-line weekly update. Separate completed work from next steps.
As of Thursday noon, the team has 8 scripts planned.
Sam finished 5 on Wednesday. On Thursday, Sam retitled 2 of those
and finished 1 more from the original 8.
A Friday 8 pm rehearsal is planned. The venue is unconfirmed.
Jo must confirm the venue by 4 pm Thursday.
Flag missing details. Do not open other sessions or send anything.
```

**Check two details.** Changing a title doesn't add a script. The notes don't say who will write the remaining two.

> **Done** — 6 of 8 scripts are complete. Two got new titles.
>
> **Next** — The last 2 scripts have no named owner or deadline. Jo must confirm the venue by 4 pm Thursday for the planned Friday 8 pm rehearsal.

<details>
<summary><strong>What happened in two live trials?</strong></summary>

We used fictional inputs in real Orca sessions. The coordinating Bot ran each step, and Keyflow chose models and effort levels from the local catalog.

- **Weekly update.** The first model drafted the update at `medium` effort and assigned the remaining scripts to Sam without evidence. A second model, configured for `high` effort, caught that assumption and asked if the new script was part of the original eight. The coordinator clarified the count and sent feedback to the original session. The final draft kept the total at six and marked the owner and deadline as unspecified. The exercise above includes that clarification.
- **Stale search results.** At `xhigh` effort, the model suggested numbering searches. We ran a small program that searched for apple, banana and apple again, then returned results in reverse order. The original code showed stale results after two of three responses. Matching the search term still failed once. Accepting only the newest request ID passed all three checks.

In an earlier version the coordinator had to prompt the writer for a completion report after the first draft appeared. A clarification to the reviewer triggered a duplicate response, which we counted as one review. We didn't compare costs or turnaround times.

</details>

### What changed after a second opinion?

A book club needed 12 ticket sales to break even. Fifteen people were interested and six were willing to put down a deposit. One model suggested booking once 12 people paid deposits. The other pointed out that willingness, deposits and ticket sales are different. The final recommendation was to collect interest for free and wait for 12 actual sales before booking.

We ran this three-step exercise in Orca with fictional numbers. Replaying the same completion event did not launch another task. The coordinating Bot must handle each completion event. Missing reports pause the chain.

[Read the guide to staged work, DeepSeek chat and costs (Chinese)](references/flow.md)

## Install

[Download the ZIP](https://github.com/SENN-AI/orca-keyflow/archive/refs/heads/main.zip), extract it and open the project directory. Python 3.11 or newer is recommended. Core commands use the standard library. The optional DeepSeek chat adapter requires Node.js and a compatible Orca desktop build. On Windows, replace `python3` with `py -3`.

```sh
python3 scripts/keyflow.py demo
python3 scripts/keyflow.py demo --single
python3 install.py
```

The demos use fictional models, without contacting Orca. The installer previews the destination. To install, run the following command.

```sh
python3 install.py --apply
```

The default destination is `~/.agents/skills/orca-keyflow`. Use `--skills-dir` to choose a different parent. The installer refuses to replace an existing directory. Reload skills in your host or point your Bot directly to [SKILL.md](SKILL.md). Keep using your usual model. The Bot coordinates extra work only when needed and checks the result.

## Model selection

![Fixing a button color selects demo-mini at low effort. Tracing a race condition selects demo-pro at xhigh.](assets/effort.en.svg)

The first command keeps the edit local. The next two explicitly preview assigning it to a coding agent using the [sample catalog](examples/catalog.json).

```sh
python3 scripts/keyflow.py plan "Fix a button color"
python3 scripts/keyflow.py plan "Fix a button color" --role code --catalog-file examples/catalog.json
python3 scripts/keyflow.py plan "Fix a race condition" --role code --catalog-file examples/catalog.json
```

When planning delegated work, Keyflow checks the current workspace's agents, model IDs and supported effort levels. The coordinator can supply the scope, complexity, stakes and constraints. The rules use these inputs to rank candidates. A model name alone cannot establish quality or price.

| Example task | Effort |
| --- | --- |
| Polish an intro | `low` |
| Summarize notes | `medium` |
| Design a homepage | `high` |
| Fix a race condition | `xhigh` |
| Plan an architecture change | `max` |

For other tasks, choose the corresponding role, such as `--role write` for a summary or `--role design` for a homepage. For the last row, use `--role plan --complexity architecture`.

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
