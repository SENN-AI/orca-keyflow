"""Transport for local Orca CLI calls. Never retry a mutation after a lost reply."""
import json
import os
import re
import subprocess
import sys


class Blocked(Exception):
    """A concise message that can be returned without printing private input."""


class NativeFailure(Blocked):
    def __init__(self, code, exit_code, metadata):
        super().__init__(f"Orca 未确认操作 ({code})。按原请求查证，不要重发。")
        self.exit_code = exit_code if 0 < exit_code < 126 else 2
        self.metadata = metadata


def recovery_fields(data):
    """Keep just identifiers and stage from partial responses, never free-form logs."""
    fields = {}
    def visit(node):
        if not isinstance(node, dict):
            return
        for key, value in node.items():
            if key in {"requestId", "dispatchId", "taskId", "runId", "failedStage", "operationId"}:
                if isinstance(value, str) and re.fullmatch(r"[\w.:-]{1,160}", value):
                    fields[key] = value
            elif key in {"mutation", "result", "details", "error", "data", "recovery"}:
                visit(value)
    visit(data)
    return fields


def executable():
    supplied = os.environ.get("ORCA_CLI_COMMAND")
    if supplied:
        return supplied
    if os.environ.get("ORCA_DEV_REPO_ROOT"):
        return "orca-dev"
    if sys.platform.startswith("linux") and not os.environ.get("ORCA_TERMINAL_HANDLE"):
        return "orca-ide"
    return "orca.exe" if os.name == "nt" else "orca"


def call(*args, body=None, full=False, allow_list=False, accepted_timeout=False):
    """Use argv for flags and stdin for the task. Do not inherit a paired server."""
    command = [executable(), *args, "--environment", "local", "--json"]
    if full:
        command.append("--full")
    try:
        result = subprocess.run(
            command, input=(body or "").encode("utf-8"), capture_output=True,
            timeout=120 if body is not None else 45, check=False,
        )
        data = json.loads(result.stdout)
    except FileNotFoundError as exc:
        raise Blocked("未找到 Orca CLI。请从 Orca 会话运行，或先试 demo。") from exc
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        raise Blocked("Orca 调用失败或回执无法读取。先查原任务，勿自动重发。") from exc
    if not isinstance(data, dict):
        raise Blocked("Orca 返回格式异常，请核对当前版本。")
    if (accepted_timeout and result.returncode == 2 and isinstance(data.get("result"), dict)
            and data["result"].get("status") == "timed_out"):
        return data["result"]
    if result.returncode or data.get("ok") is not True:
        error = data.get("error") or {}
        code = error.get("code", "cli_error") if isinstance(error, dict) else "cli_error"
        if not isinstance(code, str) or not re.fullmatch(r"[a-zA-Z0-9_.-]{1,80}", code):
            code = "cli_error"
        raise NativeFailure(code, result.returncode, recovery_fields(data))
    if not isinstance(data.get("result"), (dict, list) if allow_list else dict):
        raise Blocked("Orca 未返回完整结果，先核实原操作。")
    return data["result"]


def live_session():
    info = call("status")
    runtime = info.get("runtime") or {}
    if runtime.get("state") != "ready" or not runtime.get("reachable"):
        raise Blocked("本机 Orca 尚未就绪，请检查应用状态。")
    if not (info.get("caller") or {}).get("live"):
        raise Blocked("请在要接收执行结果的 Orca 会话中运行。")
    return runtime.get("appVersion")


def worker_info(dispatch):
    row = call("orchestration", "worker-show", "--dispatch", dispatch)
    if row.get("dispatchId") != dispatch:
        raise Blocked("原始派发 ID 无法核实。")
    keys = ("dispatchId", "taskId", "runId", "state", "stage", "liveness", "followUpOf",
            "terminalState", "followedBy", "waitingOnHuman", "settings")
    return {key: row[key] for key in keys if key in row}


def summarize(result):
    """Expose effective launch settings, not provider usage or the raw conversation."""
    if not all(result.get(key) for key in ("dispatchId", "taskId", "runId", "state")):
        raise NativeFailure("incomplete_receipt", 2, recovery_fields(result))
    keys = ("dispatchId", "runId", "taskId", "turnStart", "stage", "state", "followUpOf")
    row = {key: result[key] for key in keys if key in result}
    effective = (result.get("launch") or {}).get("effective") or {}
    row["effective"] = {k: effective[k] for k in ("agent", "model", "effort") if k in effective}
    row.update(recovery_fields(result))
    if row.get("stage") != "input_accepted" or row.get("state") != "ready":
        row["warning"] = "未确认接收，检查原任务。"
    return row


def follow(dispatch, body, item=None, reserve_once=None):
    """Continue a known, settled worker only. Active and ambiguous cases stay manual."""
    live_session()
    prior = worker_info(dispatch)
    current = call("orchestration", "run-current").get("runId")
    if not current or prior.get("runId") != current or prior.get("followedBy"):
        raise Blocked("仅续接当前 Run 的末次派发，请检查原会话及后续 ID。")
    if prior.get("state") != "succeeded" or prior.get("stage") != "settled":
        raise Blocked("原任务未确认成功结束，先检查状态和回执。")
    args = ["orchestration", "send", "--to", "dispatch:" + dispatch, "--type", "dispatch",
            "--subject", "Keyflow · 续接原任务", "--body-file", "-"]
    if item is not None:
        args += ["--item", str(item)]
    def send():
        return summarize(call(*args, body=body, full=True))

    row = reserve_once(send) if reserve_once else send()
    configured = (prior.get("settings") or {}).get("configured") or {}
    if (row["runId"] != current or row.get("followUpOf") != dispatch
            or any(configured.get(k) and row["effective"].get(k) != configured[k]
                   for k in ("agent", "model", "effort"))):
        row["warning"] = "续派关联或模型设置无法核实，请查原派发与新回执，不重复启动。"
    return row
