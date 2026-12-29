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
if verb == "agent" and args[0] == "installed":
    done({"agents": [{"id": "codex", "default": True}, {"id": "kimi"}, {"id": "antigravity"}]})
if verb == "agent" and args[0] == "models":
    if option("--agent") == "kimi":
        print(json.dumps({"ok": False, "error": {"code": "capability_unsupported"}}))
        sys.exit(7)
    done({"models": [{"id": "demo", "efforts": [{"value": "high"}]}]})
if verb != "orchestration":
    sys.exit(40)
if args[0] == "run-current":
    done({"runId": None if mode == "cold" else "run_demo"})
if args[0] == "worker-show":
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
      "launch": {"effective": {"agent": agent, "model": option("--model", "other" if mode == "switch" else "demo"),
                               "effort": option("--effort")}}})
