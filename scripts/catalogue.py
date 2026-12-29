"""Keep only launch capabilities from Orca. Never read accounts or prompt a model."""
import json
import re

from orca_native import Blocked, call

LEVELS = ("low", "medium", "high", "xhigh", "max")
MANUAL = ("ultra", "persistent")
ID = re.compile(r"[\w@][\w./:@+-]{0,149}")


def valid_id(value):
    return isinstance(value, str) and bool(ID.fullmatch(value))


def normalize(agents, rows):
    """Missing from a successful aggregate query means no selectable catalogue."""
    if not isinstance(rows, list) or not all(valid_id(agent) for agent in agents):
        raise Blocked("无法识别模型目录，请检查 Orca 版本或快照。")
    result = {agent: {"state": "default_only", "models": []} for agent in agents}
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or not valid_id(row.get("agent")):
            raise Blocked("模型目录中存在无效执行器。")
        agent = row["agent"]
        if agent not in result:
            continue
        if agent in seen:
            raise Blocked("模型目录中同一执行器重复出现。")
        seen.add(agent)
        records = []
        models = row.get("models")
        if not row.get("error") and isinstance(models, list):
            for model in models:
                if not isinstance(model, dict) or not valid_id(model.get("id")):
                    continue
                levels = model.get("efforts") or []
                if not isinstance(levels, list):
                    continue
                levels = [e.get("value") if isinstance(e, dict) else e for e in levels]
                if not all(valid_id(v) for v in levels):
                    continue
                label = model.get("label")
                records.append({"id": model["id"], "efforts": list(dict.fromkeys(levels)),
                                "label": label if isinstance(label, str) and len(label) < 100 else "",
                                "isDefault": model.get("isDefault") is True})
        if len({m["id"] for m in records}) != len(records):
            raise Blocked("模型目录中存在重复型号。")
        if records or row.get("state") != "default_only":
            result[agent] = {"state": "listed" if records else "unavailable", "models": records}
    return result


def discover_models(agents, selector):
    rows = call("agent", "models", "--worktree", selector, allow_list=True)
    return normalize(agents, rows)


def from_file(path):
    try:
        snapshot = json.loads(path.read_text(encoding="utf-8-sig"))
        catalog = snapshot["catalog"]
        if not isinstance(catalog, dict) or not catalog:
            raise ValueError
        rows = [{**data, "agent": agent} for agent, data in catalog.items()]
    except (OSError, TypeError, ValueError, KeyError) as exc:
        raise Blocked("需要 doctor --catalog 生成的 UTF-8 JSON 快照。") from exc
    return normalize(list(catalog), rows)


def canonical(value):
    return re.sub(r"[\s._:/-]+", "", value.casefold())


# A selection directive must precede the name. Quoted examples and separately
# supplied material are never model instructions. Explicit CLI flags win.
DIRECTIVE = re.compile(
    r"(?:^|[，,。；;\s])(?:请|麻烦)?(?:你)?(?:再|先)?(?:指定|使用|用|让|请|交给|调用|切到|use\s+|ask\s+)"
    r"\s*(?:模型\s*)?([a-z0-9@][a-z0-9 _./@:+-]{0,149})", re.I)
EFFORT = re.compile("(" + "|".join(LEVELS + MANUAL) + ")", re.I)
FAMILIES = ("gemini", "claude", "deepseek", "gpt", "kimi", "codex", "antigravity",
            "qwen", "llama", "mistral", "opencode", "grok", "glm")


def model_hint(clean):
    """Avoid looking up ordinary tools and formats such as '用 Excel 整理'."""
    for match in DIRECTIVE.finditer(clean):
        raw = match.group(1)
        if (canonical(raw).startswith(FAMILIES) or "指定" in match.group() or "模型" in match.group()
                or re.search(r"[a-z0-9][-.:/@_][a-z0-9]", raw, re.I)
                or any(EFFORT.fullmatch(word) for word in raw.split())):
            return True
    return bool(re.search(r"思考强度|推理强度|档位|reasoning effort", clean, re.I))


def named_target(text, catalog):
    text = re.sub(r'“[^”]*”|「[^」]*」|"[^"]*"|‘[^’]*’|\x60[^\x60]*\x60', "", text)
    pins = set()
    effort_only = re.search(r"(?:思考强度|推理强度|档位|effort)\s*(?:调到|设为|用|为|[=：:])?\s*"
                            r"(low|medium|high|xhigh|max|ultra|persistent)(?![a-z])", text, re.I)
    if not effort_only:
        effort_only = re.search(r"(?<![a-z0-9.-])(low|medium|high|xhigh|max|ultra|persistent)\s*"
                                r"(?:思考强度|推理强度|档位|档)", text, re.I)
    specified = effort_only.group(1).lower() if effort_only else None
    for match in DIRECTIVE.finditer(text):
        raw = match.group(1).strip().lower()
        # Split at spaces only. Never parse '-max' inside an ID or 'low-level'
        # as an effort. Exact IDs/labels outrank punctuation-insensitive aliases.
        tokens = raw.split()
        matches = set()
        level = None
        name = raw
        for end in range(len(tokens), 0, -1):
            candidate = " ".join(tokens[:end])
            remaining = tokens[end:]
            explicit = EFFORT.fullmatch(remaining[0]) if remaining else None
            if remaining and not explicit and remaining[0] not in {
                    "for", "to", "on", "and", "with", "at", "please", "low-level", "high-level"}:
                continue
            key = canonical(candidate)
            exact, aliases = set(), set()
            for agent, entry in catalog.items():
                for model in entry["models"]:
                    for value in (model["id"], model["label"]):
                        if candidate == value.casefold():
                            exact.add((agent, model["id"]))
                        elif key == canonical(value) and not EFFORT.fullmatch(tokens[end - 1]):
                            aliases.add((agent, model["id"]))
            name, level = candidate, explicit
            matches = exact or aliases
            if matches:
                break
        if not matches:
            matches = {(a, None) for a in catalog if canonical(a) == key}
        if not matches and key in FAMILIES:
            matches = {(a, m["id"]) for a, c in catalog.items() for m in c["models"]
                       if m["isDefault"] and canonical(m["id"].split("/")[-1]).startswith(key)}
        if len(matches) > 1:
            raise Blocked("点名对应多个入口，请明确 --agent 和 --model。")
        if not matches:
            if (level or key.startswith(FAMILIES) or re.search(r"\w[-./]\d", name)
                    or "指定" in match.group(0) or "模型" in match.group(0)):
                raise Blocked("无法在目录中确认点名模型，请核实名称，未换用默认值。")
            continue
        agent, model = matches.pop()
        if level and specified and level.group(1).lower() != specified:
            raise Blocked("任务包含不同的思考档位，请核实。")
        pins.add((agent, model, level.group(1).lower() if level else specified))
    if len(pins) > 1:
        raise Blocked("包含多个点名目标，请为每个角色单独指定模型。")
    if not pins:
        return {"effort": specified} if specified else {}
    agent, model, effort = pins.pop()
    return {k: v for k, v in (("agent", agent), ("model", model), ("effort", effort)) if v}
