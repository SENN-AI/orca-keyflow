"""Orca workspaces, controlled starts and a small local retry guard."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re

from orca_native import Blocked, NativeFailure, call, live_session, summarize
from routing import brief


def discover(selector):
    version = live_session()
    args = ["--worktree", selector]
    workspace = call("worktree", "show", *args).get("worktree") or {}
    if not workspace.get("id") or workspace.get("isArchived") or workspace.get("hostId") != "local":
        raise Blocked("需要可用的本机工作区。请在目标对话工作目录运行，或显式指定已有工作区。")
    rows = call("agent", "installed", *args).get("agents", [])
    if not rows:
        raise Blocked("Orca 没有列出可用的 Agent。请先在 Orca 配置一个执行器。")
    agents = [row["id"] for row in sorted(rows, key=lambda x: not x.get("default"))]
    kind = "folder" if workspace["id"].startswith("folder:") else "workspace"
    return {"orca": version, "workspace": kind, "agents": agents}, workspace


def validate_models(steps, selector):
    catalogs = {}
    for step in steps:
        if "model" not in step:
            continue
        agent = step["agent"]
        if agent not in catalogs:
            catalogs[agent] = call("agent", "models", "--agent", agent,
                                   "--worktree", selector).get("models", [])
        candidates = [m for m in catalogs[agent] if m.get("id") == step["model"]]
        if not candidates:
            raise Blocked("当前执行器没有列出指定模型，未改用默认模型。")
        efforts = {e["value"] for m in candidates for e in m.get("efforts", [])}
        if "effort" in step and step["effort"] not in efforts:
            raise Blocked("指定的思考强度不可用，未自动降档。")


def receipt_path(key):
    if not key or not re.fullmatch(r"[\w][\w./:#@+-]{0,159}", key):
        raise Blocked("实际派发需要稳定、脱敏的 --key，例如 notes-18-draft。")
    base = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
    name = hashlib.sha256(key.encode()).hexdigest()
    return base / "orca-keyflow" / (name + ".json")


def prior(key):
    try:
        row = json.loads(receipt_path(key).read_text(encoding="utf-8"))
        if not isinstance(row, dict) or not row.get("state"):
            raise ValueError
        return row
    except FileNotFoundError:
        return {"state": "no_local_receipt", "note": "仍需核实原事项与在途执行者"}
    except (OSError, ValueError) as exc:
        raise Blocked("本地标识无法确认。先查原会话，勿换键重发。") from exc


def reserve(key, execute):
    """Exclusive creation protects this host. A crash leaves the key occupied."""
    path = receipt_path(key)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise Blocked("该请求键已占用。用 receipt 查原派发，不得换键重发。") from exc
    stamp = datetime.now(timezone.utc).isoformat()
    with os.fdopen(fd, "w", encoding="utf-8") as out:
        def save(row):
            out.seek(0)
            json.dump({"created": stamp, **row}, out, ensure_ascii=True)
            out.truncate()
            out.flush()
            os.fsync(out.fileno())

        save({"state": "uncertain"})
        try:
            result = execute()
        except NativeFailure as exc:
            save({"state": "uncertain", **exc.metadata})
            raise
        save(result)
    return result


def start_one(step, args, text, run_id):
    argv = ["orchestration", "worker-start", "--agent", step["agent"],
            "--spec-file", "-", "--worktree", args.worktree]
    if run_id:
        argv += ["--run", run_id]
    if args.item is not None:
        argv += ["--item", str(args.item)]
    if args.worktree == "new-top-level":
        argv += ["--repo", args.repo, "--name", args.name]
        if args.base:
            argv += ["--base-branch", args.base]
    for opt in ("model", "effort"):
        if opt in step:
            argv.extend(["--" + opt, step[opt]])
    body = brief(text, step, args.write_scope)
    if step["role"] == "review" and args.review_history:
        body = f"请先核实受审版本 {args.head}，版本不符或无法确认时只报告缺口。\n" + body
    row = summarize(call(*argv, body=body, full=True))
    row["role"] = step["role"]
    effective = row.get("effective") or {}
    requested = {k: step[k] for k in ("agent", "model", "effort") if k in step}
    row["requested"] = requested
    row["decision"] = {k: step[k] for k in ("selection", "target", "reason", "cost", "quota",
                                          "independence", "notice") if k in step}
    if any(effective.get(k) != v for k, v in requested.items()):
        row["warning"] = "执行参数与请求不符或缺证，请核查原派发，勿重复启动。"
    if run_id and row["runId"] != run_id:
        row["warning"] = "回执与指定 Run 不一致，检查原任务。"
    return row


def launch(steps, args, text):
    run = call("orchestration", "run-current").get("runId")
    if len(steps) == 1:
        return reserve(args.key, lambda: start_one(steps[0], args, text, run))

    def batch():
        nonlocal run
        def send(step):
            try:
                return start_one(step, args, text, run)
            except Blocked as exc:
                return {"role": step["role"], "warning": str(exc),
                        **getattr(exc, "metadata", {})}

        # Bind the first task once. A simultaneous cold start could create separate Runs.
        rows = []
        pending = steps
        if not run:
            first = send(steps[0])
            rows.append(first)
            if first.get("warning"):
                return {"state": "uncertain", "workers": rows, "warning": "首项未确认，其余未派发。"}
            run = first["runId"]
            pending = steps[1:]
        with ThreadPoolExecutor(max_workers=len(pending)) as workers:
            rows.extend(workers.map(send, pending))
        if any(row.get("warning") for row in rows):
            return {"state": "uncertain", "workers": rows, "warning": "逐项核实，勿整批重发。"}
        return {"state": "accepted", "workers": rows}

    return reserve(args.key, batch)
