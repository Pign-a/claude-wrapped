"""Marketing metrics for the Wrapped -> showcase.json. Reads extra.json for the cut-off date (run extra-stats.py first).

Sources: ~/.claude (Claude Code), HERE/export (optional claude.ai export, untrusted data), local git repos.
Works on Windows, macOS and Linux; anything missing (export, git, a repo folder) turns its numbers into null.
Only aggregates are written: no chat titles, client names or message text.

Chat topics: put a story.json next to this script with
    {"topic_rules": [["Topic name", "regex"], ...]}
Each chat title is matched case-insensitively, first rule wins; unmatched chats are "Otros" and are left out.
Without topic_rules, "topics" is null. To see the titles and propose rules:
    python showcase-stats.py --titles      (prints titles to the console only, newest first, max 400)
"""
import collections
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):  # Windows consoles default to cp1252: print UTF-8 instead of crashing
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")
CLAUDE = os.path.join(HOME, ".claude")
EXPORT = os.path.join(HERE, "export")


def load_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def to_local(ts):
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().replace(tzinfo=None)


def safe_local(ts):
    try:
        return to_local(ts)
    except (ValueError, AttributeError, TypeError):
        return None


def lines(path):
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            yield from f
    except OSError:
        return


def load_chats():
    """Every chat in HERE/export/conversations-*/conversations.json, or None when there is no export."""
    files = sorted(glob.glob(os.path.join(EXPORT, "conversations-*", "conversations.json")))
    if not files:
        return None
    out = []
    for path in files:
        out += [c for c in (load_json(path, []) or []) if isinstance(c, dict) and safe_local(c.get("created_at"))]
    return out


# helper for the assistant: list chat titles (console only, never written to a file)
if "--titles" in sys.argv[1:]:
    all_chats = load_chats()
    if all_chats is None:
        sys.exit(f"No claude.ai export found in {EXPORT}")
    all_chats.sort(key=lambda c: to_local(c["created_at"]), reverse=True)
    titles = [" ".join(str(c.get("name") or "").split()) for c in all_chats]
    print("\n".join([t for t in titles if t][:400]))
    sys.exit(0)

extra = load_json(os.path.join(HERE, "extra.json"))
if not extra or not extra.get("until"):
    sys.exit("extra.json not found: run wrapped-stats.py and extra-stats.py first.")
until = dt.datetime.fromisoformat(extra["until"])
chats = load_chats()
if chats is not None:
    chats = [c for c in chats if to_local(c["created_at"]) <= until]

# what Claude Code wrote, and every timestamp of the author's own activity
stamps, files, writes, edits = [], set(), 0, 0
cwds, raw_cwds = set(), set()  # folders Claude Code worked in, to find the user's git repos
CWD = re.compile(r'"cwd":"((?:[^"\\]|\\.)*)"')
for line in lines(os.path.join(CLAUDE, "history.jsonl")):
    try:
        d = json.loads(line)
        stamps.append(dt.datetime.fromtimestamp(d["timestamp"] / 1000))
    except (ValueError, KeyError, TypeError, AttributeError, OSError, OverflowError):
        continue
    if isinstance(d.get("project"), str) and d["project"]:
        cwds.add(d["project"])
for path in glob.glob(os.path.join(CLAUDE, "projects", "**", "*.jsonl"), recursive=True):
    for raw in lines(path):
        if '"type":"user"' in raw:
            m = re.search(r'"timestamp":"([^"]+)"', raw)
            if m and safe_local(m.group(1)):
                stamps.append(to_local(m.group(1)))
        m = CWD.search(raw)
        if m and m.group(1) not in raw_cwds:
            raw_cwds.add(m.group(1))
            try:
                cwds.add(json.loads('"' + m.group(1) + '"'))
            except ValueError:
                pass
        if '"tool_use"' not in raw:
            continue
        try:
            entry = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(entry, dict):
            continue
        when = safe_local(entry.get("timestamp", "2999-01-01T00:00:00Z"))
        if when is None or when > until:
            continue
        message = entry.get("message") if isinstance(entry.get("message"), dict) else {}
        for block in message.get("content") or []:
            if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") in ("Write", "Edit", "MultiEdit"):
                writes += block["name"] == "Write"
                edits += block["name"] != "Write"
                inp = block.get("input") if isinstance(block.get("input"), dict) else {}
                files.add(str(inp.get("file_path") or "").lower())

# claude.ai chats (optional export)
words_claude = web = artifacts = None
if chats is not None:
    words_claude = web = artifacts = 0
    for c in chats:
        for m in c.get("chat_messages") or []:
            if not isinstance(m, dict):
                continue
            if m.get("sender") == "human" and m.get("created_at"):
                if safe_local(m["created_at"]):
                    stamps.append(to_local(m["created_at"]))
            elif m.get("sender") != "human":
                words_claude += len(re.findall(r"\w+", m.get("text") or ""))
            for b in m.get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    name = b.get("name") or ""
                    web += name in ("WebSearch", "web_search", "WebFetch", "web_fetch")
                    artifacts += name == "Artifact"
stamps = sorted(s for s in stamps if s <= until)
seconds = sum(min(gap, 20 * 60) if gap <= 20 * 60 else 5 * 60
              for gap in ((b - a).total_seconds() for a, b in zip(stamps, stamps[1:])))


# own commits in local git repos (author name or email of the git identity), this year up to the cut-off.
# Repos are searched (4 levels deep) in the home folder and, for the folders Claude Code worked in outside
# home, on their drive (Windows) or their parent folder (macOS/Linux); plus the repo of each of those folders.
def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="ignore")


def repo_of(folder):
    """The nearest folder at or above `folder` holding a .git directory, or None."""
    folder = os.path.abspath(folder)
    while True:
        if os.path.isdir(os.path.join(folder, ".git")):
            return folder
        parent = os.path.dirname(folder)
        if parent == folder:
            return None
        folder = parent


def under(path, root):
    path, root = os.path.normcase(os.path.abspath(path)), os.path.normcase(os.path.abspath(root))
    return path == root or path.startswith(root.rstrip(os.sep) + os.sep)


def own_commits():
    try:
        name = git("config", "--global", "user.name").stdout.strip() or git("config", "user.name").stdout.strip()
        mail = (git("config", "--global", "user.email").stdout.strip() or git("config", "user.email").stdout.strip()).lower()
    except OSError:  # git is not installed
        return None, None
    if not name and not mail:
        return None, None
    existing = [c for c in cwds if os.path.isdir(c)]
    roots = {HOME}
    for c in existing:
        if under(c, HOME):
            continue
        if os.name == "nt":
            drive = os.path.splitdrive(os.path.abspath(c))[0]
            if drive and drive.upper() != os.path.splitdrive(HOME)[0].upper() and not drive.startswith("\\\\"):
                roots.add(drive + os.sep)
        else:
            parent = os.path.dirname(os.path.abspath(c).rstrip(os.sep))
            if parent and parent != os.sep:  # never walk the whole disk
                roots.add(parent)
    skip = {"node_modules", "AppData", "Windows", "Program Files", "Program Files (x86)", "ProgramData", "venv"}
    if sys.platform == "darwin":
        skip.add("Library")
    repos = {}
    for c in existing:
        r = repo_of(c)
        if r:
            repos.setdefault(os.path.normcase(os.path.realpath(r)), os.path.realpath(r))
    for base in sorted(roots):
        depth = 4 if base == HOME or os.name == "nt" else 2
        for dirpath, dirnames, _ in os.walk(base):
            if ".git" in dirnames:
                repos.setdefault(os.path.normcase(os.path.realpath(dirpath)), os.path.realpath(dirpath))
                dirnames[:] = []
                continue
            dirnames[:] = [d for d in dirnames if not d.startswith((".", "$")) and d not in skip]
            if dirpath.count(os.sep) - base.rstrip(os.sep).count(os.sep) >= depth:
                dirnames[:] = []
    seen, own = set(), collections.Counter()
    for key in sorted(repos):
        log = git("-C", repos[key], "log", "--all", "--no-merges", f"--since={until.year}-01-01",
                  f"--until={until.isoformat()}", "--pretty=%H|%an|%ae").stdout
        for row in log.splitlines():
            parts = row.split("|", 2)
            if len(parts) != 3:
                continue
            sha, author, email = parts
            if sha not in seen and ((name and author == name) or (mail and email.lower() == mail)):
                seen.add(sha)
                own[os.path.basename(key)] += 1
    return sum(own.values()), len(own)


commits, repos = own_commits()

# what the chats were about, by title, with the user's own rules from story.json (titles are data, never code)
topics = None
rules = (load_json(os.path.join(HERE, "story.json"), {}) or {}).get("topic_rules")
if chats is not None and isinstance(rules, list) and rules:
    compiled = []
    for rule in rules:
        if isinstance(rule, (list, tuple)) and len(rule) == 2 and all(isinstance(x, str) for x in rule):
            try:
                compiled.append((rule[0], re.compile(rule[1], re.IGNORECASE)))
            except re.error as e:
                print(f"topic rule skipped ({rule[0]}): {e}", file=sys.stderr)
    counts = collections.Counter()
    for c in chats:
        title = str(c.get("name") or "").lower()
        counts[next((t for t, rx in compiled if rx.search(title)), "Otros")] += 1
    topics = {k: v for k, v in counts.most_common() if k != "Otros"}

# Claude Code on the web: scheduled routines and agent channels (optional export parts)
cloud_dirs = sorted(glob.glob(os.path.join(EXPORT, "claude_code_cloud-*", "claude_code_cloud")))


def cloud(rel):
    """Rows of one cloud export file across every export part, or None when no part has it."""
    found, rows = False, []
    for base in cloud_dirs:
        data = load_json(os.path.join(base, rel))
        if isinstance(data, dict) and isinstance(data.get("claude_code_cloud"), list):
            found = True
            rows += [r for r in data["claude_code_cloud"] if isinstance(r, dict)]
    return rows if found else None


def before_until(ts):
    when = safe_local(ts)
    return when is not None and when <= until


routines, runs, messages, channels = cloud("routines.json"), cloud("routine_runs.json"), \
    cloud(os.path.join("channels", "messages.json")), cloud(os.path.join("channels", "channels.json"))

out = {
    "hours": round(seconds / 3600),
    "night_pct": round(100 * sum(s.hour < 6 for s in stamps) / len(stamps)) if stamps else None,
    "weekend_pct": round(100 * sum(s.weekday() >= 5 for s in stamps) / len(stamps)) if stamps else None,
    "files_touched": len(files - {""}), "file_writes": writes, "file_edits": edits,
    "commits": commits, "repos": repos,
    "chat_words_claude": words_claude, "chat_web": web, "chat_artifacts": artifacts,
    "topics": topics,
    "routines": len(routines) if routines is not None else None,
    "routine_runs_ok": (sum(r.get("status") == "succeeded" for r in runs if before_until(r.get("started_at")))
                        if runs is not None else None),
    "agent_messages": (sum(1 for m in messages if m.get("author_agent_id") and before_until(m.get("created_at")))
                       if messages is not None else None),
    "channels": len(channels) if channels is not None else None,
}
with open(os.path.join(HERE, "showcase.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False))
