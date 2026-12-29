"""Offline subprocess fixture, never touches a real Orca session."""
from pathlib import Path
from itertools import count
import json
import sys
import time

verb = Path(sys.argv[0]).name
args = sys.argv[1:]
mode = Path("scenario").read_text(encoding="utf-8")
assert "--environment" in args and args[args.index("--environment")+1] == "local"
assert "--json" in args


def option(name, default=None):
    return args[args.index(name) + 1] if name in args else default


def done(data):
    print(json.dumps({"ok": True, "result": data}))
    sys.exit(0)


if verb == "status":
    done({"caller": {"live": mode != "no_caller"}, "runtime": {
        "reachable": True, "state": "ready", "appVersion": "fixture"}})
if verb == "worktree":
    done({"worktree": {"id": "folder:demo", "hostId": "local"}})
if verb == "agent" and args[0] == "wait" and mode == "failed_turn":
    done({"status": "done", "turn": "own", "requestId": "req", "orcaSessionId": "session", "outcome": "failure"})
if verb == "agent" and args[0] == "installed":
    done({"agents": [{"id": "codex", "default": True}, {"id": "kimi"}, {"id": "antigravity"}]})
if verb == "agent" and args[0] == "models":
    if not option("--agent"):
        if Path("catalog.json").exists():
            done(json.loads(Path("catalog.json").read_text(encoding="utf-8")))
        done([{"agent": agent, "models": [{"id": "demo", "isDefault": True,
               "efforts": [{"value": "high"}]}]} for agent in ["codex", "antigravity"]])
    if option("--agent") == "kimi":
        print(json.dumps({"ok": False, "error": {"code": "capability_unsupported"}}))
        sys.exit(7)
    done({"models": [{"id": "demo", "efforts": [{"value": "high"}]}]})
if verb != "orchestration":
    sys.exit(40)
if args[0] == "run-current":
    done({"runId": None if mode == "cold" else "run_demo"})
if args[0] == "task-list":
    tasks = []
    for path in sorted(Path(".").glob("received-*.json")):
        sent = json.loads(path.read_text())
        argv = sent["argv"]
        name = argv[argv.index("--agent") + 1] if "--agent" in argv else "original"
        record = {"provenance": "worker_report", "outcome": "succeeded", "messageId": "message_" + name,
                  "body": "report-" + name}
        if mode == "missing":
            record.pop("body")
        if mode == "duplicate":
            record["messageId"] = "same"
        tasks.append({"id": "task_" + name, "run_id": "run_demo", "status": "completed",
                      "spec": sent["body"] + ("changed" if mode == "tampered" else ""),
                      "result": json.dumps(record)})
    done({"runId": "run_demo", "tasks": tasks})
if args[0] == "worker-show":
    if mode.startswith("flow") or mode in ("missing", "duplicate", "tampered", "pending"):
        dispatch = option("--dispatch")
        done({"dispatchId": dispatch, "runId": "run_demo", "taskId": dispatch.replace("dispatch_", "task_"),
              "stage": "input_accepted" if mode == "pending" else "settled",
              "state": "ready" if mode == "pending" else "succeeded",
              "settings": {"configured": {"model": "demo"}}})
    if "--full" in args:
        done({"worker": {"startOptions": {"launch": {"effective": {
            "agent": "codex", "model": "demo", "effort": "high"}}}}})
    done({"dispatchId": option("--dispatch"), "runId": "run_demo", "stage": "settled",
          "settings": {"configured": {"model": "demo"}},
          "state": "succeeded", "followedBy": "another" if mode == "continued" else None})
assert args[0] in ("worker-start", "send")
assert "--full" in args and option("--spec-file", option("--body-file")) == "-"
text = sys.stdin.buffer.read().decode("utf-8")
agent = option("--agent", "original")
# Concurrent append to the same regular file can lose records on Windows.
# Keep the launch order for sequential calls without serializing parallel workers.
for number in count():
    try:
        out = Path(f"received-{number:04d}.json").open("x", encoding="utf-8")
    except FileExistsError:
        continue
    with out:
        json.dump({"argv": args, "body": text}, out)
    break
if mode == "empty":
    sys.exit(0)
if mode == "incomplete":
    done({"taskId": "task_42", "mutation": {"requestId": "req_42"}})
if mode == "bad" or (mode == "partial" and agent == "kimi"):
    print(json.dumps({"ok": False, "error": {"code": "launch_error", "details": {
        "requestId": "req_42", "failedStage": "agent_readiness", "privateText": text}}}))
    sys.exit(9)
if mode == "slow":
    time.sleep(0.35)
if mode == "mismatch":
    agent = "wrong"
done({"state": "ready", "dispatchId": "dispatch_" + agent, "taskId": "task_" + agent,
      "followUpOf": option("--to").split(":", 1)[1] if args[0] == "send" else None,
      "mutation": {"requestId": "request_42"}, "runId": "run_demo", "stage": "input_accepted",
      "launch": {"effective": {"agent": "codex" if agent == "original" and mode.startswith("flow") else agent,
                               "model": option("--model", "other" if mode == "switch" else "demo"),
                               "effort": option("--effort", "high" if mode.startswith("flow") else None)}}})
