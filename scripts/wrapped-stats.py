#!/usr/bin/env python3
"""Claude Wrapped stats: reads your own Claude Code prompt history and writes stats.json.

Run:  python3 wrapped-stats.py [year]
Reads ~/.claude/history.jsonl (every prompt you typed into Claude Code on this computer) and the
desktop-app prompts stored in ~/.claude/projects. Works on Windows, macOS and Linux.
Pasted text is NOT counted: the history stores only a "[Pasted text]" marker in its place.
Nothing leaves your machine. stats.json is written next to this script.
"""
import collections, datetime, json, os, re, sys

if hasattr(sys.stdout, "reconfigure"):  # Windows consoles default to cp1252: print UTF-8 instead of crashing
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
YEAR = int(sys.argv[1]) if len(sys.argv) > 1 else datetime.date.today().year
PATH = os.path.expanduser(os.environ.get("WRAPPED_HISTORY", "~/.claude/history.jsonl"))
UNTIL = os.environ.get("WRAPPED_UNTIL")  # optional lock, e.g. 2026-12-03T10:28 (keeps a posted number fixed)
PASTE = re.compile(r"\[(Pasted text|Image) #\d+[^\]]*\]")

rows = []
with (open(PATH, encoding="utf-8", errors="ignore") if os.path.isfile(PATH) else open(os.devnull)) as f:
    for line in f:
        try:
            d = json.loads(line)
        except ValueError:
            continue
        ts = d.get("timestamp") if isinstance(d, dict) else None
        if not isinstance(ts, (int, float)) or not ts:
            continue
        dt = datetime.datetime.fromtimestamp(ts / 1000)
        if dt.year == YEAR and not (UNTIL and dt > datetime.datetime.fromisoformat(UNTIL)):
            rows.append((dt, (d.get("display") or "").strip(), d.get("sessionId")))
# Prompts typed in the desktop app are not in history.jsonl: read them from the session transcripts.
def desktop_rows():
    import glob
    seen = set()
    root = os.path.expanduser("~/.claude/projects")
    for path in glob.glob(os.path.join(root, "**", "*.jsonl"), recursive=True):
        if "subagents" in path.replace(os.sep, "/").split("/"):
            continue
        with open(path, encoding="utf-8", errors="ignore") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(d, dict) or d.get("type") != "user" or d.get("entrypoint") != "claude-desktop":
                    continue
                if d.get("isSidechain") or d.get("isMeta") or d.get("isCompactSummary"):
                    continue
                c = (d.get("message") or {}).get("content")
                if isinstance(c, list):
                    if any(b.get("type") == "tool_result" for b in c if isinstance(b, dict)):
                        continue
                    c = "\n".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
                text = re.sub(r"<(system-reminder|pasted_content|artifact-view-context)\b[^>]*>.*?</\1[^>]*>", " ", c or "", flags=re.S).strip()
                kind = (d.get("origin") or {}).get("kind")
                cmd = re.search(r"<command-name>(.*?)</command-name>", text, re.S)
                if kind not in ("human", None) or (kind is None and not cmd):
                    continue
                if cmd:
                    args = re.search(r"<command-args>(.*?)</command-args>", text, re.S)
                    text = (cmd.group(1) + " " + (args.group(1) if args else "")).strip()
                elif text.startswith(("<", "[Request interrupted")):
                    continue
                ts = d.get("timestamp")
                if not text or not isinstance(ts, str) or (ts, text) in seen:
                    continue
                seen.add((ts, text))
                try:
                    dt = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().replace(tzinfo=None)
                except ValueError:
                    continue
                yield dt, text, d.get("sessionId")

for dt, text, sid in desktop_rows():
    if dt.year == YEAR and not (UNTIL and dt > datetime.datetime.fromisoformat(UNTIL)):
        rows.append((dt, text, sid))
rows.sort(key=lambda r: r[0])
if not rows:
    sys.exit(f"No prompts found for {YEAR} in {PATH} (file missing, or Claude Code not used this year)")

days = collections.Counter(r[0].date() for r in rows)
months = collections.Counter(r[0].strftime("%Y-%m") for r in rows)
weeks = collections.Counter((r[0] - datetime.timedelta(days=r[0].weekday())).strftime("%Y-%m-%d") for r in rows)
hours = collections.Counter(r[0].hour for r in rows)
commands = collections.Counter(r[1].split()[0] for r in rows if r[1].startswith("/") and not r[1].startswith("//") and "/" not in r[1].split()[0][1:])
BUILT_IN = {"/clear", "/model", "/mcp", "/exit", "/logout", "/login", "/compact", "/config", "/help", "/resume", "/init", "/cost", "/status", "/doctor", "/permissions", "/memory", "/agents", "/hooks", "/ide", "/vim", "/theme", "/fast", "/rewind", "/usage", "/context", "/export", "/add-dir", "/plugin", "/upgrade", "/setup"}
words = collections.Counter()
typed_words = 0
for _, text, _ in rows:
    text = PASTE.sub(" ", text)
    toks = re.findall(r"[^\W\d_]+", text.lower())
    typed_words += len(toks)
    words.update(toks)
# longest run of consecutive active days
d_sorted = sorted(days)
best = cur = 1
for a, b in zip(d_sorted, d_sorted[1:]):
    cur = cur + 1 if (b - a).days == 1 else 1
    best = max(best, cur)
first = rows[0]
busiest_day, busiest_n = days.most_common(1)[0]
peak_hour, peak_n = hours.most_common(1)[0]
stats = {
    "year": YEAR,
    "source": PATH,
    "prompts": len(rows),
    "active_days": len(days),
    "sessions": len({r[2] for r in rows if r[2]}),
    "prompts_per_active_day": round(len(rows) / len(days)),
    "typed_words_excluding_pastes": typed_words,
    "first_prompt": {"when": first[0].strftime("%d/%m/%Y %H:%M"), "text": PASTE.sub("[paste]", first[1])[:120]},
    "last_prompt": rows[-1][0].strftime("%d/%m/%Y"),
    "busiest_day": {"date": busiest_day.strftime("%d/%m/%Y"), "prompts": busiest_n},
    "peak_hour": {"hour": f"{peak_hour:02d}:00", "prompts": peak_n},
    "prompts_before_6am": sum(1 for r in rows if r[0].hour < 6),
    "longest_streak_days": best,
    "by_month": dict(sorted(months.items())),
    "top_commands_excluding_built_ins": ([[c, n] for c, n in commands.most_common(40) if c not in BUILT_IN][:5]
        if len([c for c in commands if c not in BUILT_IN]) >= 3 else [[c, n] for c, n in commands.most_common(5)]),
    "by_week": dict(sorted(weeks.items())),
    # Spanish words, stored under the original keys so the cards keep working
    "word_checks": {k: sum(len(re.findall(rx, PASTE.sub(" ", t).lower())) for _, t, _ in rows) for k, rx in {
        "why": r"\bpor\s+qu[eé]\b", "please": r"\b(?:por\s*favor|porfa|porfis)\b", "thanks": r"\bgracias\b",
        "sorry": r"\b(?:perd[oó]n|disculp\w*)\b", "perfect": r"\bperfect[oa]\b", "amazing": r"\bincre[ií]ble\b",
        "no": r"\bno\b", "yes": r"\bsí\b"}.items()},
    "top_exact_prompts": [[t, n] for t, n in collections.Counter(r[1] for r in rows if r[1]).most_common(5)],
}
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stats.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(stats, f, indent=2, ensure_ascii=False)
print(json.dumps(stats, indent=2, ensure_ascii=False))
