"""Deterministic task sizing and explainable model/effort selection."""
import json
from pathlib import Path
import re
import time

from catalogue import LEVELS, named_target, valid_id
from orca_native import Blocked
from routing import ROLES
from intent import intent

BUDGETS = ("balanced", "economy", "quality", "included")
COSTS = ("included", "low", "standard", "unknown", "premium")
BASE = {"write": 1, "research": 2, "plan": 2, "discuss": 2, "design": 2,
        "code": 2, "verify": 1, "review": 2}
LIGHT = r"润色|改写|精简|缩成|改个字|错别字|措辞|按钮.{0,6}(?:颜色|文案)|拼写|typo|button colou?r|polish"
DEEP = (r"跨模块|多个?模块|复杂|并发|死锁|疑难|架构|根因|深入思考|深度推理|重大|核心系统|"
        r"数据一致性|分布式|竞态|deadlock|race condition|cross.module|complex|architecture")
CRITICAL = r"重大商业决策|线上事故|生产故障|核心数据|资金|不可逆|全局架构|高风险|critical|incident"
ARCH = r"(?:全局|难回退|不可逆|重大).{0,8}架构(?:取舍|决策|选择|设计)?"
ESCALATE = r"复测仍失败|复测失败|多次失败|反复失败|结论冲突|证据冲突|仍未解决|再深入一档"
LIGHT_MODEL = r"(?:^|[-_/.])(mini|flash|fast|nano|haiku|small|lite|luna)(?:$|[-_/.:])"
STRONG_MODEL = r"(?:^|[-_/.])(pro|opus|astra|reasoner|thinking|large)(?:$|[-_/.:])"


def read_policy(config):
    policy = config.get("policy", {})
    error = Blocked("policy 无效，请检查预算、允许名单或模型配置。")
    if not isinstance(policy, dict) or set(policy) - {"budget", "profiles", "allowed_agents"}:
        raise error
    if policy.get("budget", "balanced") not in BUDGETS:
        raise error
    allowed = policy.get("allowed_agents", [])
    if not isinstance(allowed, list) or not all(valid_id(a) for a in allowed):
        raise error
    profiles = policy.get("profiles", {})
    if not isinstance(profiles, dict):
        raise error
    for key, p in profiles.items():
        if not valid_id(key) or not isinstance(p, dict) or set(p) - {
                "cost", "quota", "cooldown_until", "tier", "roles", "family", "enabled"}:
            raise error
        if (p.get("cost", "unknown") not in COSTS or p.get("tier", "general") not in
                ("light", "general", "strong") or not isinstance(p.get("roles", []), list)
                or not all(isinstance(r, str) and r in ROLES for r in p.get("roles", []))
                or not valid_id(p.get("family", "unknown")) or type(p.get("enabled", True)) is not bool):
            raise error
        for field in ("quota", "cooldown_until"):
            n = p.get(field, 0)
            if type(n) is not int or not 0 <= n <= (100 if field == "quota" else 9999999999):
                raise error
    return policy


def resources(policy, path=None):
    """Optional short-lived local usage data. It can restrict, never enable, a model."""
    target = path or Path.home() / ".config" / "orca-keyflow" / "resources.json"
    if path is None and not target.exists():
        return policy
    try:
        data = json.loads(target.read_text(encoding="utf-8-sig"))
        if (not isinstance(data, dict) or set(data) != {"valid_until", "profiles"}
                or type(data["valid_until"]) is not int or data["valid_until"] <= time.time()):
            raise ValueError
        updates = read_policy({"policy": {"profiles": data["profiles"]}})["profiles"]
        profiles = dict(policy.get("profiles", {}))
        for key, item in updates.items():
            if set(item) - {"quota", "cooldown_until"}:
                raise ValueError
            merged = dict(profiles.get(key, {}))
            if "quota" in item:
                merged["quota"] = min(item["quota"], merged.get("quota", 100))
            if "cooldown_until" in item:
                merged["cooldown_until"] = max(item["cooldown_until"], merged.get("cooldown_until", 0))
            profiles[key] = merged
        return {**policy, "profiles": profiles}
    except (OSError, ValueError) as exc:
        raise Blocked("额度快照已过期或无效，先更新可信数据。") from exc


def assess(text, role, args, budget):
    level = BASE[role]
    reason = "按角色常规难度"
    if re.search(LIGHT, text, re.I) and role not in {"review", "discuss"}:
        level, reason = 0, "局部或文字小改"
    elif re.search(r"简单|小修|常规|单点|simple|routine", text, re.I):
        level, reason = min(level, 1), "单点任务"
    if re.search(DEEP, text, re.I):
        level, reason = 3, "复杂分析或跨模块问题"
    if intent(text) == "decision" and level < 2:
        level, reason = 2, "需要比较证据和不同意见"
    if args.complexity:
        level = {"simple": 0, "normal": 1, "complex": 3, "architecture": 4}[args.complexity]
        reason = "主控指定复杂度"
    critical = bool(re.search(CRITICAL, text, re.I)) or args.importance == "critical"
    if critical:
        level, reason = max(level, 3), "高影响决策"
    elif args.importance == "important" or re.search(r"重要|关键决策|重点核对", text):
        level, reason = max(level, 2), "重要交付"
    if re.search(ARCH, text) and role in {"plan", "code", "discuss", "review"}:
        level, reason = 4, "重大架构取舍"
    if budget == "economy" and level == 1 and role in {"write", "verify"}:
        level, reason = 0, "常规任务优先节省"
    if budget == "quality" and level < 3:
        level, reason = level + 1, "优先质量"
    if (args.escalate or re.search(ESCALATE, text)) and level < 3:
        level, reason = level + 1, "复测或分歧后提升一档"
    return level, reason, critical


def family_of(model):
    stem = model.lower().split("/")[-1]
    return re.split(r"[-_.:0-9]", stem, maxsplit=1)[0] or stem


def permitted(profiles, agent, model, budget):
    base = profiles.get(agent, {})
    detail = profiles.get(agent + ":" + model, {}) if model else {}
    for p in (base, detail):
        if not p.get("enabled", True) or p.get("quota") == 0 or p.get("cooldown_until", 0) > time.time():
            return None
    result = {**base, **detail}
    result["cost"] = result.get("cost", "unknown")
    if budget == "included" and result["cost"] != "included":
        return None
    if "quota" in result:
        result["quota"] = min(base.get("quota", 100), detail.get("quota", 100))
    return result


def choose_effort(model, level, explicit):
    levels = model["efforts"]
    if explicit:
        return (explicit, 0) if explicit in levels else (None, None)
    choices = [(abs(i - level), i, name) for i, name in enumerate(LEVELS)
               if name in levels and (i < 4 or level == 4)]
    if choices:
        distance, index, name = min(choices)
        if level == 0 and index > 2:
            return None, None
        return name, distance
    if levels:
        return None, None  # Never pick a manual-only strength automatically.
    return None, 2


def ranked_option(role, agent, model, prefs, level, budget, profile, distance, author, author_family):
    mid = model["id"]
    family = profile.get("family") or (family_of(mid) if mid else None)
    tier = profile.get("tier")
    if not tier:
        tier = ("light" if re.search(LIGHT_MODEL, mid, re.I) else
                "strong" if re.search(STRONG_MODEL, mid, re.I) else "general")
    # Model names are tie-breakers, not claims about pricing or quality.
    desired = "light" if level <= 1 else "strong"
    score = 45 if role in profile.get("roles", []) else 0
    if agent in prefs:
        score += 36 - 12 * prefs.index(agent)
    if mid:
        score += 12 if tier == desired else (4 if tier == "general" else -8)
        score += 6 if model["isDefault"] else 0
        if level >= 2 and tier == "light":
            score -= 20
        if role in {"design", "discuss"} and re.search(r"gemini.*neon", mid, re.I):
            score += 16
        if role in {"design", "review"} and re.search(r"gemini.*carbon", mid, re.I):
            score += 12
    else:
        score -= 6
    score -= distance * (18 if level >= 3 else 6)
    score -= COSTS.index(profile["cost"]) * ({"economy": 17, "quality": 1}.get(budget, 5))
    if profile.get("quota", 100) <= 10:
        score -= 35
    if role in {"discuss", "review"} and (author or author_family):
        score += 42 if author and agent != author else 0
        if author_family and family:
            score += 62 if family != author_family else -62
    return score, family


def select_one(step, catalog, hard, policy, args, text, budget, author, author_family):
    role = step["role"]
    level, reason, critical = assess(text, role, args, budget)
    prefs = ROLES[role][1]
    choices = []
    for agent, listing in catalog.items():
        if hard.get("agent", agent) != agent or agent not in policy.get("allowed_agents", catalog):
            continue
        if listing["state"] == "unavailable":
            continue
        opaque = listing["state"] == "default_only"
        if args.command == "flow" and opaque:
            continue
        if opaque and (hard.get("model") or hard.get("effort") or level >= 2
                       or role not in {"write", "verify", "research"} or getattr(args, "write_scope", None)):
            continue
        for model in listing["models"] or [{"id": "", "efforts": [], "isDefault": True}]:
            mid = model["id"]
            if hard.get("model", mid) != mid:
                continue
            profile = permitted(policy.get("profiles", {}), agent, mid, budget)
            if profile is None:
                continue
            effort, distance = choose_effort(model, level, hard.get("effort"))
            if args.command == "flow" and not effort:
                continue
            if distance is None:
                continue
            if not hard.get("effort") and (critical or level >= 3) and effort not in LEVELS[2:]:
                continue
            if not hard.get("model") and not model["isDefault"] and not model["efforts"] and not profile.get("roles"):
                continue
            score, family = ranked_option(role, agent, model, prefs, level, budget, profile,
                                          distance, author, author_family)
            if (role in {"design", "review"} and re.search(r"视觉比对|像素对比|界面复核", text)
                    and re.search(r"gemini.*carbon", mid, re.I)):
                score += 35
            choice = {"agent": agent, "family": family, "target": LEVELS[level], "reason": reason,
                      "cost": profile["cost"], "quota": profile.get("quota", "unknown"),
                      "selection": "pinned" if hard.get("model") or hard.get("effort") else "auto"}
            if mid:
                choice["model"] = mid
            if effort:
                choice["effort"] = effort
            if not mid or not effort:
                choice["notice"] = "使用宿主默认值，无法确认型号或档位。"
            elif effort != LEVELS[level]:
                choice["notice"] = "遵循指定档位。" if hard.get("effort") else "按支持档位就近选择。"
            if role in {"review", "discuss"}:
                choice["independence"] = ("unknown" if not author_family or not family else
                                          "same_family" if family == author_family else "different_family")
            choices.append((score, agent, mid, choice))
    if not choices:
        raise Blocked(f"{role} 找不到满足点名、目录、强度及预算约束的模型。请核对 doctor --catalog 和 policy，未派发。")
    return max(choices, key=lambda c: (c[0], c[1], c[2]))[-1]


def budget_for(text, args, policy):
    budget = args.budget or policy.get("budget", "balanced")
    if policy.get("budget") == "included" or re.search(r"零额外费用|仅用套餐|不能花钱|不产生额外费用|不额外付费", text):
        budget = "included"
    elif not args.budget:
        if re.search(r"节省额度|省钱优先|低成本优先", text):
            budget = "economy"
        elif re.search(r"质量优先", text):
            budget = "quality"
    return budget


def follow_constraints(text, args, policy, previous):
    policy = resources(policy, args.resources)
    budget = budget_for(text, args, policy)
    agent, model = previous.get("agent"), previous.get("model")
    prior = {agent: {"models": [{"id": model, "isDefault": True, "label": ""}] if model else []}} if agent else {}
    named = named_target(text, prior)
    if any(previous.get(k) != v for k, v in named.items()):
        raise Blocked("续接不能切换模型或档位，请先核对原会话。")
    if (budget == "included" or policy.get("profiles") or "allowed_agents" in policy):
        if (not agent or agent not in policy.get("allowed_agents", [agent])
                or not permitted(policy.get("profiles", {}), agent, model, budget)):
            raise Blocked("原会话无法满足当前预算、额度或执行器范围，未续派。")


def resolve(route, text, args, config, catalog, *, offline_demo=False):
    policy = {} if offline_demo else resources(read_policy(config), args.resources)
    budget = budget_for(text, args, policy)
    route["budget"] = budget
    pins = {k: getattr(args, k) for k in ("agent", "model", "effort") if getattr(args, k)}
    named = {} if pins.get("model") else named_target(text, catalog)
    if "agent" in named and pins.get("agent", named["agent"]) != named["agent"]:
        raise Blocked("指令中的模型和执行器冲突。")
    author = args.author
    author_family = family_of(args.author_model) if args.author_model else None
    for step in route["steps"]:
        role = step["role"]
        mapped = config.get(route["mode"], {}).get(role) or config.get("roles", {}).get(role)
        hard = {**named, **pins}
        if not hard.get("agent") and mapped:
            hard = {**mapped, **hard}
        picked = select_one(step, catalog, hard, policy, args, text, budget, author, author_family)
        for key in ("agent", "model", "effort"):
            step.pop(key, None)
        step.update(picked)
        if role == "review":
            step["review"] = "different_agent" if author and author != picked["agent"] else "fresh_session"
        if route["route"] != "parallel" and role in {"write", "code", "design", "plan", "research"}:
            author, author_family = picked["agent"], picked["family"]
    return route
