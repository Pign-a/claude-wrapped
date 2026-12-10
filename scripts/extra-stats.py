"""Extra numbers for the Wrapped: models, tokens, tool use, hours, skills and plugins. Writes extra.json.

Uses the same cut-off moment as stats.json so every card talks about the same data: the first run freezes
it in extra.json ("until") and later runs reuse it. Run wrapped-stats.py first.

Sources (all optional except the prompts that wrapped-stats.py finds): ~/.claude (Claude Code),
the Claude desktop app's session folder, and HERE/export (a claude.ai data export, untrusted data).
Works on Windows, macOS and Linux. Only aggregates are written: no prompt or chat text.
"""
import collections
import contextlib
import datetime
import glob
import io
import json
import os
import re
import runpy
import sys

if hasattr(sys.stdout, "reconfigure"):  # Windows consoles default to cp1252: print UTF-8 instead of crashing
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")
CLAUDE = os.path.join(HOME, ".claude")
PROJECTS = os.path.join(CLAUDE, "projects")
STATS = os.path.join(HERE, "stats.json")
EXPORT = os.path.join(HERE, "export")


def load_json(path, default=None):
    """Read a JSON file; a missing or broken file gives `default`."""
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def to_local(ts):
    return datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().replace(tzinfo=None)


def transcripts():
    return glob.glob(os.path.join(PROJECTS, "**", "*.jsonl"), recursive=True)


def lines(path):
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            yield from f
    except OSError:
        return


if not os.path.exists(STATS):
    sys.exit("stats.json not found: run wrapped-stats.py first.")
before = load_json(STATS, {})
frozen = os.path.join(HERE, "extra.json")
frozen_until = (load_json(frozen, {}) or {}).get("until")
if frozen_until:
    until = datetime.datetime.fromisoformat(frozen_until)
else:
    until = datetime.datetime.fromtimestamp(os.path.getmtime(STATS)).replace(microsecond=0)
os.environ["WRAPPED_UNTIL"] = until.isoformat()
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(os.path.join(HERE, "wrapped-stats.py"))
rows = g["rows"]
after = g["stats"]
print("prompts antes:", before.get("prompts"), "| recontados:", after["prompts"])

hours = [0] * 24
weekdays = [0] * 7
for dt, _, _ in rows:
    hours[dt.hour] += 1
    weekdays[dt.weekday()] += 1

# Claude Code's own usage cache. Older versions or fresh installs may not have it: then every number
# comes from the session transcripts alone.
cache = load_json(os.path.join(CLAUDE, "stats-cache.json"), {}) or {}
cut = cache.get("lastComputedDate") or ""
KEYS = (("input_tokens", "inputTokens"), ("output_tokens", "outputTokens"),
        ("cache_read_input_tokens", "cacheReadInputTokens"), ("cache_creation_input_tokens", "cacheCreationInputTokens"))

msgs, tools, oldest, skill_calls, agent_calls = {}, {}, "9", {}, {}
skill_dirs = set()  # skill names seen in "Base directory for this skill: <path>" (skills typed as /name)
BASE_DIR = re.compile(r"Base directory for this skill: ([^\r\n]+)")


def strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from strings(v)


for f in transcripts():
    for line in lines(f):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if not isinstance(d, dict):
            continue
        if "Base directory for this skill:" in line:
            for s in strings(d.get("message")):
                for path in BASE_DIR.findall(s):
                    parts = [p for p in re.split(r"[\\/]+", path.strip()) if p]
                    if parts:
                        skill_dirs.add(parts[-1])
        m = d.get("message") or {}
        ts = d.get("timestamp", "")
        if d.get("type") != "assistant" or not ts or not isinstance(m, dict) or m.get("model") in (None, "<synthetic>"):
            continue
        try:
            local = to_local(ts)
        except (ValueError, AttributeError):
            continue
        if local > until:
            continue
        day = ts[:10]
        oldest = min(oldest, day)
        key = m.get("id") or d.get("uuid")
        usage = m.get("usage") or {}
        if key not in msgs or (usage.get("output_tokens") or 0) >= (msgs[key][2].get("output_tokens") or 0):
            msgs[key] = (day, m["model"], usage)
        for b in m.get("content") or []:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                tools[b.get("id")] = (b.get("name"), day)
                inp = b.get("input") if isinstance(b.get("input"), dict) else {}
                if b.get("name") == "Skill":
                    skill_calls[b.get("id")] = (str(inp.get("skill", "")), local)
                elif b.get("name") in ("Agent", "Task"):
                    agent_calls[b.get("id")] = (str(inp.get("subagent_type", "")), local)

# Totals up to `cut` come from Claude Code's own cache; later days from the session transcripts.
models = collections.defaultdict(collections.Counter)
for name, u in (cache.get("modelUsage") or {}).items():
    for _, k in KEYS:
        models[name][k] += u.get(k, 0)
for day, model, u in msgs.values():
    if day > cut:
        for src, k in KEYS:
            models[model][k] += u.get(src) or 0


def pretty(model):
    parts = [p for p in model.replace("claude-", "").split("-") if not (p.isdigit() and len(p) == 8)] or [model]
    return parts[0].capitalize() + " " + ".".join(parts[1:])


totals = collections.Counter()
ranking = []
for name, c in models.items():
    totals.update(c)
    ranking.append({"name": pretty(name), "processed": sum(c.values()), "written": c["outputTokens"]})
ranking.sort(key=lambda r: -r["processed"])

names = collections.Counter(n for n, _ in tools.values())
daily = cache.get("dailyActivity") or []
tool_total = sum(a.get("toolCallCount", 0) for a in daily) + sum(1 for _, day in tools.values() if day > cut)

active = {r[0].date() for r in rows}


def add_day(ts):
    try:
        d = (datetime.datetime.fromtimestamp(ts / 1000) if isinstance(ts, (int, float)) else to_local(ts))
    except (ValueError, TypeError, OSError, AttributeError, OverflowError):
        return
    if d.year == until.year and d <= until:
        active.add(d.date())


for f in transcripts():
    for line in lines(f):
        m = re.search(r'"timestamp":"([^"]+)"', line)
        if m:
            add_day(m.group(1))
for a in daily:
    if a.get("date"):
        add_day(a["date"] + "T15:00:00+00:00")


def desktop_app_dirs():
    """The Claude desktop app's data folder on this OS (it may not exist)."""
    if sys.platform.startswith("win"):
        base = [os.environ.get("APPDATA") or os.path.join(HOME, "AppData", "Roaming")]
    elif sys.platform == "darwin":
        base = [os.path.join(HOME, "Library", "Application Support")]
    else:
        base = [os.environ.get("XDG_CONFIG_HOME") or os.path.join(HOME, ".config")]
    return [os.path.join(b, "Claude") for b in base]


for app in desktop_app_dirs():
    for folder in ("claude-code-sessions", "local-agent-mode-sessions"):
        for f in glob.glob(os.path.join(app, folder, "**", "local_*.json"), recursive=True):
            d = load_json(f, {})
            if isinstance(d, dict):
                for k in ("createdAt", "lastActivityAt"):
                    if d.get(k):
                        add_day(d[k])

# claude.ai chats, only if an export was unzipped into HERE/export (conversations-000, -001, ...)
chats = None
chat_files = sorted(glob.glob(os.path.join(EXPORT, "conversations-*", "conversations.json")))
if chat_files:
    n_chats, mine, chat_days, chat_months, chat_first = 0, 0, set(), collections.Counter(), None
    for path in chat_files:
        for c in load_json(path, []) or []:
            if not isinstance(c, dict) or not c.get("created_at"):
                continue
            try:
                created = to_local(c["created_at"])
            except (ValueError, AttributeError):
                continue
            if created > until:
                continue
            n_chats += 1
            chat_first = min(chat_first or created, created)
            for m in c.get("chat_messages") or []:
                if not isinstance(m, dict):
                    continue
                try:
                    when = to_local(m.get("created_at") or c["created_at"])
                except (ValueError, AttributeError):
                    continue
                if m.get("sender") == "human" and when <= until:
                    mine += 1
                    chat_days.add(when.date())
                    chat_months[when.strftime("%Y-%m")] += 1
    active |= chat_days
    chats = {"chats": n_chats, "messages": mine, "days": len(chat_days),
             "first": chat_first.date().isoformat() if chat_first else None,
             "by_month": dict(sorted(chat_months.items()))}
ordered = sorted(active)
streak = current = 1 if ordered else 0
for a, b in zip(ordered, ordered[1:]):
    current = current + 1 if (b - a).days == 1 else 1
    streak = max(streak, current)

text = [g["PASTE"].sub(" ", t).lower() for _, t, _ in rows]
WORDS = {"no": r"\bno\b", "ahora": r"\bahora\b", "quiero": r"\bquiero\b", "bien": r"\bbien\b",
         "dale": r"\bdale\b", "perfecto": r"\bperfect[oa]\b"}
said = {w: sum(len(re.findall(rx, t)) for t in text) for w, rx in WORDS.items()}

# Slash commands the user typed (built-ins included) and when each was first used.
cj = load_json(os.path.join(HOME, ".claude.json"), {}) or {}
try:
    first_start = to_local(cj["firstStartTime"]).date().isoformat()
except (KeyError, TypeError, ValueError, AttributeError):
    first_start = None
cmd_first, cmd_count = {}, collections.Counter()
for d, t, _ in rows:
    m = re.match(r"/([\w:.-]+)", t.strip())
    if m:
        cmd_count[m.group(1)] += 1
        cmd_first.setdefault(m.group(1), d)
skill_uses, skill_when = collections.Counter(), {}
for name, when in skill_calls.values():
    if name:
        skill_uses[name] += 1
        skill_when[name] = min(skill_when.get(name, when), when)

# Skill and agent use, grouped by plugin namespace ("plugin:skill" -> "plugin").
# Counted: skills Claude ran (Skill tool), skills the user typed as /name (only names known to be skills:
# namespaced, run by the Skill tool, or loaded from a skill folder; built-in commands are not skills),
# and agents launched from a plugin (namespaced subagent_type; built-in agents have no namespace).
BUILT_IN = {c.lstrip("/") for c in g.get("BUILT_IN", ())}
known_skills = (set(skill_uses) | skill_dirs) - BUILT_IN
uses = []  # (namespace or None, skill or agent name, kind, when)
for d, t, _ in rows:
    m = re.match(r"/([\w:.-]+)", t.strip())
    if m and (":" in m.group(1) or m.group(1) in known_skills):
        name = m.group(1)
        uses.append((name.split(":", 1)[0] if ":" in name else None, name, "skill", d))
for name, when in skill_calls.values():
    if name:
        uses.append((name.split(":", 1)[0] if ":" in name else None, name, "skill", when))
for name, when in agent_calls.values():
    if ":" in name:
        uses.append((name.split(":", 1)[0], name, "agent", when))

fam_uses, fam_first = collections.Counter(), {}
plug = collections.defaultdict(lambda: {"skill_uses": 0, "agent_uses": 0, "since": None, "top": collections.Counter()})
for ns, name, kind, when in uses:
    fam = ns or name
    fam_uses[fam] += 1
    fam_first[fam] = min(fam_first.get(fam, when), when)
    if ns:
        p = plug[ns]
        p[kind + "_uses"] += 1
        p["since"] = min(p["since"] or when, when)
        if kind == "skill":
            p["top"][name.split(":", 1)[1]] += 1
families = [{"name": f, "uses": c, "since": fam_first[f].date().isoformat()}
            for f, c in sorted(fam_uses.items(), key=lambda kv: (-kv[1], kv[0]))[:8]]
plugins = sorted(({"name": ns, "skill_uses": p["skill_uses"], "agent_uses": p["agent_uses"],
                   "uses": p["skill_uses"] + p["agent_uses"], "since": p["since"].date().isoformat(),
                   "top": [[k, v] for k, v in sorted(p["top"].items(), key=lambda kv: (-kv[1], kv[0]))[:5]]}
                  for ns, p in plug.items()), key=lambda r: (-r["uses"], r["name"]))[:8]

mcp_names = collections.Counter(n for n, _ in tools.values() if n and n.startswith("mcp__") and not n.startswith("mcp__ccd_"))
browser = sum(c for n, c in mcp_names.items() if n.startswith(("mcp__Claude_Browser__", "mcp__playwright__")))
settings = load_json(os.path.join(CLAUDE, "settings.json"), {}) or {}
norm = lambda p: re.sub(r"--claude-worktrees-.*$", "", re.sub(r"[^A-Za-z0-9-]", "-", p))
try:
    folders = {norm(d) for d in os.listdir(PROJECTS)}
except OSError:
    folders = set()
for line in lines(os.path.join(CLAUDE, "history.jsonl")):
    try:
        folders.add(norm(json.loads(line).get("project") or ""))
    except (ValueError, AttributeError, TypeError):
        pass
folders.discard("")
model_first = {}
for entry in cache.get("dailyModelTokens") or []:
    for name in entry.get("tokensByModel") or {}:
        model_first[name] = min(model_first.get(name, entry["date"]), entry["date"])
for day_, model_, _ in msgs.values():
    model_first[model_] = min(model_first.get(model_, day_), day_)
adoption = {
    "model_first": model_first,
    "first_start": first_start,
    "commands_first": {k: v.date().isoformat() for k, v in cmd_first.items()},
    "skill_first": {k: v.date().isoformat() for k, v in skill_when.items()},
    "families": families,
    "browser_actions": browser,
    "mcp_calls": sum(mcp_names.values()) - browser,
    "mcp_servers": len({n.split("__")[1] for n in mcp_names}),
    "task_plans": names["mcp__ccd_turn__update_plan"],
    "questions": names["AskUserQuestion"],
    "plugins_enabled": sum(1 for v in (settings.get("enabledPlugins") or {}).values() if v),
    "projects": len(folders),
}

out = {
    "chats": chats,
    "adoption": adoption,
    "plugins": plugins,
    "active_days": len(active),
    "streak": streak,
    "words": said,
    "until": until.isoformat(),
    "hours": hours,
    "weekdays": weekdays,
    "tokens_since": (cache.get("firstSessionDate") or "")[:10] or (oldest if oldest != "9" else None),
    "tokens_total": sum(totals.values()),
    "tokens": {k: totals[k] for _, k in KEYS},
    "models": ranking,
    "tool_actions": tool_total,
    "transcripts_since": oldest if oldest != "9" else None,
    "terminal_commands": names["Bash"] + names["PowerShell"],
    "file_edits": names["Edit"] + names["Write"] + names["MultiEdit"] + names["NotebookEdit"],
    "subagents": names["Agent"] + names["Task"],
    "web_searches": names["WebSearch"] + names["WebFetch"],
}
with open(frozen, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, ensure_ascii=False)
print(json.dumps({k: v for k, v in out.items() if k != "models"}, ensure_ascii=False))
