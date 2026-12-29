"""Read only a verified Kimi turn. Preserve unknown costs and separate estimates."""
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re

from orca_native import Blocked

COUNTERS = ("inputOther", "inputCacheRead", "inputCacheCreation", "output")


def kimi_usage(session, model):
    unknown = {"state": "unknown", "amount": None}
    if not isinstance(session, str) or not re.fullmatch(r"session_[a-f0-9-]{36}", session):
        return unknown
    root = Path.home().resolve() / ".kimi-code" / "sessions"
    try:
        paths = list(root.glob(f"wd_*/{session}/agents/main/wire.jsonl"))
        if len(paths) != 1 or paths[0].resolve() != paths[0] or paths[0].stat().st_size > 16_000_000:
            return unknown
        with paths[0].open(encoding="utf-8") as f:
            rows = [r for r in map(json.loads, f) if isinstance(r, dict) and
                    r.get("type") == "usage.record" and r.get("usageScope") == "turn"]
        # The chat bridge allows exactly one successful submission. Do not add
        # step.end counters to the turn record or apportion a multi-turn file.
        if len(rows) != 1 or rows[0].get("model") != model:
            return unknown
        values = rows[0]["usage"]
        if any(type(values[k]) is not int or values[k] < 0 for k in COUNTERS):
            return unknown
        tokens = {k: values[k] for k in COUNTERS}
        return {"state": "recorded", "tokens": tokens, "total": sum(tokens.values()), "amount": None}
    except (OSError, ValueError, KeyError, TypeError):
        return unknown


def money(value):
    try:
        result = Decimal(str(value))
        if result.is_finite() and 0 <= result <= 1_000_000_000 and result.as_tuple().exponent >= -12:
            return result
    except InvalidOperation:
        pass
    raise Blocked("金额与每百万 token 单价必须是非负有限数。")


def price(row, rates, charges):
    rid = row["requestId"]
    if rid in charges:
        return "provided_bill", money(charges[rid])
    entry = rates.get(row.get("model"))
    tokens = row.get("usage", {}).get("tokens")
    if not isinstance(entry, dict) or not tokens:
        return "unknown", None
    if any(k not in entry for k in COUNTERS if tokens[k]):
        return "unknown", None
    return "estimate", sum(tokens[k] * money(entry.get(k, 0)) for k in COUNTERS) / Decimal(1_000_000)


def cost_report(rows, path=None):
    try:
        table = json.loads(path.read_text(encoding="utf-8-sig")) if path else {}
        if (not isinstance(table, dict) or set(table) - {"rates", "charges", "currency"}
                or (table and not re.fullmatch("[A-Z]{3}", table.get("currency", "")))
                or not all(isinstance(table.get(k, {}), dict) for k in ("rates", "charges"))):
            raise ValueError
    except (OSError, TypeError, ValueError):
        raise Blocked("费用文件应提供三位大写 currency，以及 rates 或 charges。") from None
    result, seen, amounts = [], set(), []
    for row in rows:
        rid = row.get("requestId")
        if not rid:
            raise Blocked("缺少可核对的请求编号，不能计费。")
        if rid in seen:
            continue
        seen.add(rid)
        basis, amount = price(row, table.get("rates", {}), table.get("charges", {}))
        amounts.append(amount)
        result.append({**row, "basis": basis, "amount": None if amount is None else str(amount)})
    known = bool(result) and None not in amounts
    return {"currency": table.get("currency"), "entries": result, "unique": len(result),
            "total": str(sum(amounts)) if known else None,
            "includes_estimates": any(r["basis"] == "estimate" for r in result),
            "unknown": amounts.count(None)}
