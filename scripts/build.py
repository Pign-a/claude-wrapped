"""Builds wrapped.html (Spanish, 1080x1920) from stats.json, extra.json, showcase.json and story.json.

Numbers come only from the three stats files. story.json holds what a person has to decide or write
(milestones, their own plugin, topic names); every card whose data is missing is left out.

No number is typed here. The animation is a pure function of time, so any moment can be
captured exactly: ?t=12.5 freezes that second, ?capture hides the player controls.
"""
import base64
import datetime
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE


def load(name, default=None):
    path = os.path.join(HERE, name)
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else default


S = load("stats.json")
X = load("extra.json", {})
SH = load("showcase.json", {})
ST = load("story.json", {})

MONTHS = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
DAYS = "lunes martes miércoles jueves viernes sábado domingo".split()


def n(v):
    return f"{int(v):,}".replace(",", ".")


def dec(v, places=1):
    return f"{v:.{places}f}".replace(".", ",")


def day(text, weekday=False):
    d = datetime.datetime.strptime(text[:10], "%d/%m/%Y" if "/" in text else "%Y-%m-%d")
    out = f"{d.day} de {MONTHS[d.month - 1]}"
    return f"{DAYS[d.weekday()]} {out}" if weekday else out


def img(name):
    with open(os.path.join(HERE, name), "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode()


def count(value, cls="huge", delay=0.35):
    return f'<div class="{cls}" data-in="{delay}" data-count="{int(value)}">{n(value)}</div>'


def line(text, cls="lead", delay=0.2):
    return f'<div class="{cls}" data-in="{delay}">{text}</div>'


def columns(values, labels, peak, empty="", height=820):
    top = max(values) or 1
    out = []
    for i, (v, lab) in enumerate(zip(values, labels)):
        bar = (f'<i style="height:{max(6, v / top * (height - 110)):.0f}px" data-grow="y" data-in="{0.4 + i * 0.045:.2f}"></i>'
               if v else f'<u data-in="{0.4 + i * 0.045:.2f}">{empty}</u>')
        value = f'<b data-in="{0.8 + i * 0.045:.2f}">{n(v)}</b>' if v and len(values) <= 12 else ""
        out.append(f'<div class="col{" peak" if i == peak else ""}">{value}{bar}<em data-in="{0.4 + i * 0.045:.2f}">{lab}</em></div>')
    return f'<div class="cols" style="height:{height}px">{"".join(out)}</div>'


def ranking(items, delay=0.4):
    top = max(v for _, v, _ in items) or 1
    out = []
    for i, (name, value, extra) in enumerate(items):
        d = delay + i * 0.12
        out.append(
            f'<div class="rank{" first" if i == 0 else ""}" data-in="{d:.2f}"><div class="rhead"><span>{name}</span><strong>{n(value)}</strong></div>'
            f'<div class="track"><i style="width:{max(1.2, value / top * 100):.1f}%" data-grow="x" data-in="{d + 0.1:.2f}"></i></div>'
            f'{f"<small>{extra}</small>" if extra else ""}</div>')
    return "".join(out)


def tiles(items, delay=0.4, cls=""):
    return f'<div class="tiles {cls}">' + "".join(
        f'<div class="tile" data-in="{delay + i * 0.12:.2f}"><strong data-count="{int(v)}" data-in="{delay + i * 0.12:.2f}">{n(v)}</strong><span>{label}</span></div>'
        for i, (v, label) in enumerate(items)) + "</div>"


scenes = []


def scene(key, accent, second, body, long=False):
    scenes.append({"key": key, "accent": accent, "second": second, "body": body, "seconds": 6.0 if long else 4.0})


def has(d, *keys):
    return all(d.get(k) not in (None, 0, [], {}) for k in keys)


year = S["year"]
first_date, first_time = S["first_prompt"]["when"].split(" ")
CH = X.get("chats") or None
TK_SINCE = X.get("tokens_since") or X.get("transcripts_since")
since_month = lambda: MONTHS[int(TK_SINCE[5:7]) - 1] if TK_SINCE else ""
millions = lambda v: f"{n(round(v / 1e6))} M"
start_day = CH["first"] if CH else datetime.datetime.strptime(first_date, "%d/%m/%Y").date().isoformat()

# portada
scene("cover", "#C6F24E", "#7B5CFF", f"""<div class="center">
<div class="spot" style="width:230px;height:185px;margin-bottom:50px"></div>
<div class="title" data-in="0.3" data-out="0.6" data-sink="1">Mi {year} con Claude</div>
{line("Wrapped", "giant", 0.55)}
{line(f"Del {day(start_day)} al {day(S['last_prompt'])}", "note", 0.9)}</div>""")

# hitos: written with the person in story.json -> "milestones": [["YYYY-MM-DD", "texto"], ...]
steps = sorted(ST.get("milestones") or [])[:7]
MS_GAP = min(0.6, 3.8 / max(1, len(steps)))
if len(steps) >= 3:
    rows = "".join(
        f'<div class="tl-row" data-in="{0.9 + i * MS_GAP:.2f}"><i class="dot"></i><strong>{day(d)}</strong><span>{text}</span></div>'
        for i, (d, text) in enumerate(steps))
    scene("milestones", "#FF8A73", "#F7A1C4", f"""{line(ST.get("milestones_intro", "Así fue la adopción"))}
{line("Hitos del año", "title accent small", 0.35)}
<div class="tl"><div class="tl-line" data-grow="y" data-in="0.7"></div>{rows}</div>""", long=True)

# total
extra_lines = [f"En <b>{n(S['sessions'])}</b> sesiones."]
if CH:
    extra_lines.append(f"Más <b>{n(CH['messages'])}</b> mensajes en <b>{n(CH['chats'])}</b> chats.")
if X.get("active_days"):
    extra_lines.append(f"Y actividad en <b>{n(X['active_days'])}</b> días distintos.")
scene("prompts", "#C6F24E", "#30B0C7", f"""<div class="center">{line("Se mandaron")}
{count(S["prompts"])}
{line("prompts a Claude Code", "title accent small", 0.6)}
{"".join(line(t, "lead", 1.4 + i * 0.2) for i, t in enumerate(extra_lines))}</div>""")

# horas
if has(SH, "hours"):
    scene("hours", "#30E0C8", "#7B5CFF", f"""<div class="center">{line("Trabajando codo a codo")}
{count(SH["hours"])}
{line("horas con Claude", "title accent", 0.6)}
{line(f"Unas <b>{n(round(SH['hours'] / 8))}</b> jornadas de 8 horas.", "lead", 1.4)}
{line(f"El <b>{SH.get('night_pct', 0)} %</b> fue de madrugada y el <b>{SH.get('weekend_pct', 0)} %</b>, en fin de semana.", "lead", 1.6)}
{line("Estimado con la hora de cada mensaje.", "note", 2.0)}</div>""")

# meses
CM = (CH or {}).get("by_month", {})
start_month = min([int(first_date[3:5])] + ([int(CH["first"][5:7])] if CH else []))
end_month = int(S["last_prompt"][3:5])
month_values = [S["by_month"].get(f"{year}-{m:02d}", 0) + CM.get(f"{year}-{m:02d}", 0) for m in range(start_month, end_month + 1)]
if len(month_values) >= 3:
    month_labels = [MONTHS[m - 1][:3] for m in range(start_month, end_month + 1)]
    peak_month = max(range(len(month_values)), key=month_values.__getitem__)
    empty_months = [MONTHS[start_month + i - 1] for i, v in enumerate(month_values) if not v]
    foot = ["Prompts de Claude Code más mensajes en chats." if CH else "Prompts de Claude Code por mes."]
    if empty_months:
        foot.append(f"{' y '.join(empty_months).capitalize()}: sin datos.")
    if X.get("until") and end_month == datetime.datetime.fromisoformat(X["until"]).month:
        foot.append(f"{MONTHS[end_month - 1].capitalize()} recién arranca.")
    scene("months", "#C6F24E", "#4b46c8", f"""{line("El mes más fuerte fue")}
{line(MONTHS[start_month + peak_month - 1], "title accent", 0.35)}
{columns(month_values, month_labels, peak_month, "sin<br>datos")}
{line(" ".join(foot), "note", 1.6)}""")

# día récord
scene("record", "#A2A3F5", "#7B5CFF", f"""<div class="center">{line("El día récord")}
{count(S["busiest_day"]["prompts"])}
{line("prompts en un solo día", "title accent", 0.7)}
{line(day(S["busiest_day"]["date"], weekday=True), "lead", 1.4)}</div>""")

# racha
streak = X.get("streak") or S.get("longest_streak_days") or 0
if streak >= 2:
    scene("streak", "#FFD166", "#FF6E5A", f"""<div class="center">{line("La racha más larga")}
{count(streak)}
{line("días seguidos con Claude", "title accent small", 0.8)}</div>""")

# tokens
tk, total = X.get("tokens") or {}, X.get("tokens_total") or 0
if total >= 1e6 and tk:
    share = lambda k: dec(tk.get(k, 0) / total * 100)
    scene("tokens", "#30E0C8", "#4b46c8", f"""{line("Desde " + since_month() + " se procesaron")}
{count(round(total / 1e6), "huge")}
{line("millones de tokens", "title accent", 0.6)}
<div class="stack" data-in="1.2"><i style="width:{tk.get("cacheReadInputTokens", 0) / total * 100:.2f}%" data-grow="x" data-in="1.35"></i></div>
{line(f"El <b>{share('cacheReadInputTokens')} %</b> fue releer el caché: contexto que ya había visto.", "lead", 1.5)}
<div class="tiles"><div class="tile" data-in="2.2"><strong>{millions(tk.get("outputTokens", 0))}</strong><span>millones de tokens escritos por Claude</span></div><div class="tile" data-in="2.35"><strong>{millions(tk.get("cacheCreationInputTokens", 0))}</strong><span>millones guardados en caché</span></div></div>""", long=True)

# modelos: the top five, the rest grouped by family (Fable 5, 5.1...)
models = (X.get("models") or [])[:5]
if len(models) >= 2:
    shown = {m["name"] for m in models}
    groups = {}
    for m in X["models"]:
        if m["name"] not in shown and " " in m["name"]:
            fam_name, ver = m["name"].split(" ", 1)
            groups.setdefault(fam_name, []).append((ver, m["processed"]))
    extra_rows = []
    for fam_name, rest in groups.items():
        try:
            vers = ", ".join(sorted((v for v, _ in rest), key=float))
        except ValueError:
            vers = ", ".join(v for v, _ in rest)
        extra_rows.append((f"{fam_name} {vers}", sum(p for _, p in rest)))
    listed = [(m["name"], m["processed"]) for m in models] + sorted(extra_rows, key=lambda r: -r[1])[:2]
    items = "".join(
        f'<div class="rank{" first" if i == 0 else ""}" data-in="{0.5 + i * 0.1:.2f}"><div class="rhead"><span>{name}</span><strong>{millions(p)}</strong></div>'
        f'<div class="track"><i style="width:{max(1.2, p / listed[0][1] * 100):.1f}%" data-grow="x" data-in="{0.6 + i * 0.1:.2f}"></i></div></div>'
        for i, (name, p) in enumerate(listed))
    scene("models", "#A2A3F5", "#FF6E5A", f"""{line("El modelo más usado")}
{line(models[0]["name"], "title accent", 0.35)}
<div class="list tight">{items}</div>
{line("M = millones de tokens procesados desde " + since_month() + ", con caché incluido.", "note", 1.6)}""")

# lo que se construyó
if has(SH, "commits"):
    built = [(SH[k], label) for k, label in (("repos", "repositorios propios con commits este año"),
                                              ("files_touched", "archivos creados o editados por Claude Code")) if SH.get(k)]
    scene("commits", "#C6F24E", "#FF6E5A", f"""<div class="center">{line("Lo que salió de todo esto")}
{count(SH["commits"])}
{line("commits en proyectos propios", "title accent small", 0.6)}
{tiles(built, 1.3, "big") if built else ""}</div>""")

# lo que hizo Claude
if has(X, "tool_actions"):
    acts = [(X.get(k), label) for k, label in (("terminal_commands", "comandos de terminal"), ("file_edits", "ediciones de archivos"),
                                               ("subagents", "subagentes lanzados"), ("web_searches", "búsquedas y lecturas web")) if X.get(k)]
    scene("tools", "#FF8A73", "#7B5CFF", f"""{line("Claude no solo contestó. Desde " + since_month() + " hizo")}
{count(X["tool_actions"])}
{line("acciones con herramientas", "title accent small", 0.6)}
{line(f"De esas, desde el {day(X['transcripts_since'])}:", "note", 1.1) if X.get("transcripts_since") else ""}
{tiles(acts[:4], 1.3)}""")

# agentes en la nube (only with the claude.ai export)
if has(SH, "routines"):
    cloud = [(SH.get(k), label) for k, label in (("routines", "rutinas programadas que corren sin pedirlas"), ("routine_runs_ok", "ejecuciones automáticas completas"),
                                                 ("agent_messages", "mensajes escritos por agentes"), ("channels", "canales de trabajo con agentes")) if SH.get(k)]
    scene("agents", "#A2A3F5", "#30B0C7", f"""{line("Mientras tanto, en la nube")}
{line("Agentes que trabajan solos", "title accent mid", 0.35)}
{tiles(cloud[:4], 0.9, "big")}
{line(ST["agents_line"], "lead", 2.0) if ST.get("agents_line") else ""}""")

# más allá del código (only with the claude.ai export)
T = SH.get("topics") or {}
if has(SH, "chat_words_claude") and len(T) >= 2:
    books = round(SH["chat_words_claude"] / 80000)
    scene("topics", "#FFD166", "#7B5CFF", f"""{line("No todo fue programar")}
{count(SH["chat_words_claude"])}
{line(f"palabras escritas por Claude en los chats" + (f": casi {books} libros" if books >= 2 else ""), "lead", 0.7)}
{line("Los temas", "note", 1.2)}
<div class="list tight">{ranking([(k, v, "") for k, v in list(T.items())[:4]], 1.3)}</div>
{line("Chats por tema, contados por su título." + (f" Más <b>{n(SH['chat_web'])}</b> búsquedas web." if SH.get("chat_web") else ""), "note", 1.9)}""")

# métodos: skills and plugins grouped by plugin; story.json "method_labels" can rename them
fam = [f for f in ((X.get("adoption") or {}).get("families") or []) if f.get("uses")][:4]
if len(fam) >= 2:
    LABELS = ST.get("method_labels") or {}
    scene("methods", "#F7A1C4", "#C6F24E", f"""{line("Los métodos que se fueron probando")}
{line(f"{len(fam)} métodos distintos", "title accent mid", 0.35)}
<div class="list">{ranking([(LABELS.get(f["name"], f["name"]), f["uses"], "desde el " + day(f["since"])) for f in fam])}</div>
{line("Cada uso es un comando o una skill de ese método.", "note", 1.6)}""")

# plugin propio: only when the person says one of their plugins is their own (story.json "plugin": {"name": ..., "line": ...})
P = None
if ST.get("plugin"):
    found = [p for p in (X.get("plugins") or []) if p["name"].lower() == ST["plugin"]["name"].lower()]
    if found and found[0].get("uses"):
        P = {**found[0], **ST["plugin"]}
if P:
    ptiles = [(v, label) for v, label in ((P.get("skill_uses"), "usos de sus skills"), (P.get("agent_uses"), "ejecuciones de sus agentes")) if v]
    scene("plugin", "#C6F24E", "#FF6E5A", f"""{line("Y además, un plugin propio")}
{line(P.get("display", P["name"]), "giant", 0.4)}
{line(P["line"], "lead", 0.9) if P.get("line") else ""}
{tiles(ptiles, 1.8) if ptiles else ""}
{line("Las skills más usadas", "note", 3.0) if P.get("top") else ""}
<div class="list tight small">{ranking([(k, v, "") for k, v in (P.get("top") or [])[:4]], 3.2)}</div>""", long=True)

# resumen
summary = [(n(S["prompts"]), "prompts")]
if SH.get("hours"):
    summary.append((n(SH["hours"]), "horas con Claude"))
if SH.get("commits"):
    summary.append((n(SH["commits"]), "commits"))
if total >= 1e6:
    summary.append((millions(total), "millones de tokens"))
if models:
    summary.append((models[0]["name"], "modelo más usado"))
if CH:
    summary.append((n(CH["chats"]), "chats"))
for v, label in ((S["sessions"], "sesiones"), (S["busiest_day"]["prompts"], "prompts en el día récord"), (streak, "días seguidos"),
                 (S.get("active_days") or X.get("active_days"), "días activos")):
    if len(summary) < 6 and v:
        summary.append((n(v), label))
summary = summary[:len(summary) // 2 * 2]   # the tiles go two by two
closing = line("Y un plugin propio: <b>" + P.get("display", P["name"]) + "</b>", "lead", 1.6) if P else ""
scene("summary", "#C6F24E", "#7B5CFF", f"""<div class="center">{line(f"Mi {year} con Claude", "lead")}
{line("Wrapped", "giant", 0.35)}
<div class="tiles summary">{"".join(f'<div class="tile" data-in="{0.7 + i * 0.12:.2f}"><strong>{v}</strong><span>{k}</span></div>' for i, (v, k) in enumerate(summary))}</div>
{closing}<div class="spot" style="width:150px;height:121px;margin-top:60px"></div></div>""")
scenes[-1]["seconds"] = 5.0
KEYS = [sc["key"] for sc in scenes]
DROP_I = KEYS.index("tokens") if "tokens" in KEYS else max(2, round(len(KEYS) / 2))

import random


def rgb(c):
    return [int(c[i:i + 2], 16) for i in (1, 3, 5)]


def mixc(a, b, p):
    return "#%02x%02x%02x" % tuple(round(u + (v - u) * p) for u, v in zip(rgb(a), rgb(b)))


# One backdrop for the whole story: five shapes keep their kind and their region; each card only
# nudges them, so between cards they glide a short way instead of being swapped.
SLOTS = [("orb", (-20, 420), 520), ("ring", (1010, 260), 760), ("orb", (1100, 1250), 560),
         ("squircle", (300, 1000), 420), ("ring", (70, 1640), 820)]


def backdrop(i):
    r = random.Random(7000 + i)
    return [[x + r.randint(-110, 110), y + r.randint(-110, 110), round(size * r.uniform(.85, 1.15))] for _, (x, y), size in SLOTS]


def shapes_html():
    r = random.Random(4242)
    return "".join(
        f'<i class="sh {kind}" data-base="{size}" data-amp="{r.randint(18, 46)}" data-sp="{r.uniform(.35, .7):.2f}" '
        f'data-ph="{r.uniform(0, 6.28):.2f}" data-spin="{r.choice([-1, 1]) * r.uniform(2, 6):.1f}" style="width:{size}px;height:{size}px"></i>'
        for kind, _, size in SLOTS)


CSS = """
*{margin:0;padding:0;box-sizing:border-box}
html,body{height:100%;background:#050507;overflow:hidden;color:#F5F5F7;font-family:Figtree,system-ui,sans-serif}
#stage{position:absolute;left:50%;top:50%;width:1080px;height:1920px;overflow:hidden;background:#07070b;transform-origin:center}
#bgl{position:absolute;inset:0;overflow:hidden}
.scene{position:absolute;inset:0;visibility:hidden;overflow:hidden}
.bg{position:absolute;inset:0;background:
 radial-gradient(95% 55% at 90% 2%,color-mix(in srgb,var(--b) 85%,transparent),transparent 72%),
 radial-gradient(90% 50% at 4% 100%,color-mix(in srgb,var(--accent) 34%,transparent),transparent 70%),
 linear-gradient(168deg,var(--d1),var(--d2))}
.sh{position:absolute;left:0;top:0;pointer-events:none;transform-origin:50% 50%}
.orb{border-radius:50%;opacity:.6;background:radial-gradient(circle at 32% 28%,rgba(255,255,255,.42),color-mix(in srgb,var(--accent) 55%,transparent) 30%,color-mix(in srgb,var(--b) 45%,transparent) 62%,transparent 71%)}
.ring{border-radius:50%;border:3px solid rgba(255,255,255,.15)}
.squircle{border-radius:26%;border:3px solid rgba(255,255,255,.13)}
.stripes{border-radius:70px;opacity:.9;background:repeating-linear-gradient(115deg,rgba(255,255,255,.11) 0 16px,transparent 16px 46px);-webkit-mask-image:linear-gradient(135deg,#000,transparent 80%);mask-image:linear-gradient(135deg,#000,transparent 80%)}
.in{position:absolute;left:88px;right:88px;top:250px;bottom:230px;display:flex;flex-direction:column}
.in>.huge{align-self:flex-start}
.center{flex:1;display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center}
#vig{position:absolute;inset:0;z-index:6;pointer-events:none;background:radial-gradient(125% 90% at 50% 45%,transparent 52%,rgba(0,0,0,.5))}
#grain{position:absolute;inset:-60px;z-index:7;pointer-events:none;opacity:.11;mix-blend-mode:overlay;background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='320' height='320'><filter id='n'><feTurbulence baseFrequency='.85' numOctaves='3'/></filter><rect width='320' height='320' filter='url(%23n)'/></svg>")}
.spark{position:absolute;top:130px;left:88px;width:62px;height:62px;z-index:8}
.tag{position:absolute;top:140px;right:88px;font:700 30px Unbounded,sans-serif;opacity:.7;z-index:8}
#bars{position:absolute;left:44px;right:44px;top:52px;display:flex;gap:8px;z-index:8}
#bars span{flex:1;height:6px;border-radius:3px;background:rgba(255,255,255,.2);overflow:hidden}
#bars i{display:block;height:100%;width:100%;border-radius:3px;background:#fff;transform-origin:left;transform:scaleX(0)}
.tl{position:relative;margin-top:44px;padding-left:76px}
.tl-line{position:absolute;left:21px;top:14px;bottom:14px;width:4px;border-radius:2px;background:linear-gradient(180deg,var(--accent),rgba(255,255,255,.12));transform-origin:top}
.tl-row{position:relative;margin-bottom:38px}
.tl-row .dot{position:absolute;left:-65px;top:14px;width:24px;height:24px;border-radius:50%;background:var(--accent);box-shadow:0 0 0 8px color-mix(in srgb,var(--accent) 25%,transparent),0 0 40px var(--accent)}
.tl-row strong{display:block;font:800 36px Unbounded,sans-serif;color:var(--accent);letter-spacing:-.02em}
.tl-row span{display:block;font-size:44px;font-weight:600;line-height:1.22;margin-top:10px}
.w{display:inline-block;vertical-align:top;overflow:hidden;padding:.1em .05em .17em;margin:-.1em -.05em -.17em}
.wi{display:inline-block}
.ghost{background:transparent!important;border-color:transparent!important;box-shadow:none!important;-webkit-backdrop-filter:none!important;backdrop-filter:none!important}
.rank.ghost .track{visibility:hidden}
.lead{font-size:50px;font-weight:600;line-height:1.3;margin-top:16px;text-wrap:balance}
.lead b{color:var(--accent);font-weight:800}
.note{font-size:36px;font-weight:500;line-height:1.4;opacity:.68;margin-top:28px;text-wrap:balance}
.title{font:800 92px/1.08 Unbounded,sans-serif;letter-spacing:-.03em;margin-top:18px;text-wrap:balance}
.title.small{font-size:66px}.title.mid{font-size:72px}
.accent{color:var(--accent)}
.giant{font:800 164px/1 Unbounded,sans-serif;letter-spacing:-.055em;color:var(--accent);margin-top:26px}
.huge{font:800 250px/1.05 Unbounded,sans-serif;letter-spacing:-.06em;margin-top:30px;font-variant-numeric:tabular-nums;white-space:nowrap;text-shadow:0 0 110px color-mix(in srgb,var(--accent) 65%,transparent),0 4px 0 rgba(0,0,0,.12)}
.mascot{width:230px;height:185px;image-rendering:pixelated;margin-bottom:50px;filter:drop-shadow(0 24px 40px rgba(0,0,0,.4))}
.mascot.small{width:150px;height:121px;margin:60px 0 0}
#clawd{position:absolute;left:0;top:0;z-index:5;pointer-events:none}
.cw{position:absolute;left:0;top:0}
.cs{position:absolute;left:-78px;top:-11px;width:156px;height:22px;border-radius:50%;background:radial-gradient(closest-side,rgba(0,0,0,.42),rgba(0,0,0,.18) 60%,transparent)}
.cb{position:absolute;left:-81px;top:-90px;width:162px;height:90px;transform-origin:50% 100%}
.cb b{position:absolute;background:#D77757}
.cb .bd{left:27px;top:0;width:108px;height:72px}
.cb .al{left:9px;top:36px;width:18px;height:18px}.cb .ar{left:135px;top:36px;width:18px;height:18px}
.cb .l1,.cb .l2,.cb .l3,.cb .l4{top:72px;width:9px;height:18px}
.cb .l1{left:36px}.cb .l2{left:54px}.cb .l3{left:99px}.cb .l4{left:117px}
.cb .e1,.cb .e2{top:18px;width:9px;height:18px;background:#1f1e1d}
.cb .e1{left:45px}.cb .e2{left:108px}
.bubble{align-self:flex-end;margin:80px 0;padding:46px 62px;background:#F5F5F7;color:#101014;border-radius:44px 44px 10px 44px;font:800 76px Unbounded,sans-serif;min-height:190px;transform-origin:100% 100%;box-shadow:0 40px 90px rgba(0,0,0,.4)}
.caret{display:inline-block;width:8px;height:70px;background:#101014;margin-left:8px;vertical-align:-8px}
.cols{display:flex;align-items:flex-end;gap:12px;margin-top:70px}
.col{flex:1;height:100%;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;min-width:0}
.col i{display:block;width:100%;border-radius:12px 12px 4px 4px;background:linear-gradient(180deg,rgba(255,255,255,.55),rgba(255,255,255,.14));transform-origin:bottom}
.col.peak i{background:linear-gradient(180deg,#fff -30%,var(--accent) 45%,color-mix(in srgb,var(--accent) 60%,transparent));box-shadow:0 0 80px color-mix(in srgb,var(--accent) 65%,transparent)}
.col b{font-size:28px;font-weight:700;margin-bottom:12px;font-variant-numeric:tabular-nums}
.col em{font-style:normal;font-size:30px;font-weight:700;opacity:.65;margin-top:18px;height:38px}
.col u{text-decoration:none;font-size:23px;line-height:1.2;text-align:center;opacity:.45;margin-bottom:10px}
.list{margin-top:56px}
.rank{margin-bottom:40px}.list.tight .rank{margin-bottom:28px}
.rhead{display:flex;justify-content:space-between;align-items:baseline;gap:20px;font-size:46px;font-weight:700;margin-bottom:14px}
.rhead strong{font:700 40px Unbounded,sans-serif;font-variant-numeric:tabular-nums}
.rank.first .rhead span{color:var(--accent)}
.list.small{margin-top:20px}.list.small .rank{margin-bottom:18px}.list.small .rhead{font-size:36px}.list.small .rhead strong{font-size:32px}.list.small .track{height:10px}
.track{height:18px;border-radius:9px;background:rgba(255,255,255,.1);overflow:hidden}
.track i{display:block;height:100%;border-radius:9px;background:linear-gradient(90deg,rgba(255,255,255,.3),rgba(255,255,255,.6));transform-origin:left}
.rank.first .track i{background:linear-gradient(90deg,color-mix(in srgb,var(--accent) 70%,#fff 0%),#fff);box-shadow:0 0 40px color-mix(in srgb,var(--accent) 60%,transparent)}
.rank small{display:block;font-size:28px;opacity:.6;margin-top:10px}
.stack{height:44px;border-radius:14px;background:rgba(255,255,255,.2);overflow:hidden;margin-top:70px}
.stack i{display:block;height:100%;background:linear-gradient(90deg,var(--accent),#fff);transform-origin:left;box-shadow:0 0 50px var(--accent)}
.tiles{display:grid;grid-template-columns:1fr 1fr;gap:22px;margin-top:48px;width:100%}
.tile{background:linear-gradient(155deg,rgba(255,255,255,.17),rgba(255,255,255,.04));border:1px solid rgba(255,255,255,.22);border-radius:32px;padding:38px 34px;text-align:left;box-shadow:inset 0 1px 0 rgba(255,255,255,.3),0 30px 60px rgba(0,0,0,.28)}
.tile strong{display:block;font:800 66px Unbounded,sans-serif;letter-spacing:-.03em;color:var(--accent);font-variant-numeric:tabular-nums;white-space:nowrap}
.tile span{display:block;font-size:32px;line-height:1.3;opacity:.78;margin-top:10px}
.tiles.big{gap:28px;margin-top:64px}.tiles.big .tile{padding:50px 40px}.tiles.big .tile strong{font-size:84px}.tiles.big .tile span{font-size:36px}
.summary{margin-top:70px}.summary .tile strong{font-size:56px}
#go{position:fixed;inset:0;margin:auto;width:340px;height:80px;border-radius:14px;border:0;background:#C6F24E;color:#101014;font:800 22px Figtree,system-ui,sans-serif;cursor:pointer;z-index:20}
.capture #go{display:none}
#ui{position:fixed;left:0;right:0;bottom:14px;display:flex;justify-content:center;gap:10px;white-space:nowrap;z-index:20}
#ui button{font:600 14px Figtree,system-ui,sans-serif;padding:9px 16px;border-radius:8px;border:1px solid rgba(255,255,255,.2);background:rgba(20,20,26,.85);color:#fff;cursor:pointer}
.capture #ui{display:none}
"""

JS = r"""
const SC=__SC__;
const stage=document.getElementById('stage'),secs=[...document.querySelectorAll('.scene')],grain=document.getElementById('grain');
const bgl=document.getElementById('bgl'),shapes=[...bgl.querySelectorAll('.sh')];
const fills=[...document.querySelectorAll('#bars i')];
const KEYS=SC.map(s=>s.key),DROP_I=__DROP__;const starts=[];let acc=0;SC.forEach(s=>{starts.push(acc);acc+=s.seconds});const TOTAL=acc;
const q=new URLSearchParams(location.search),capture=q.has('capture');
if(capture)document.documentElement.className='capture';
const clamp=v=>Math.max(0,Math.min(1,v)),eq=v=>1-Math.pow(1-v,4),io=v=>v<.5?4*v*v*v:1-Math.pow(-2*v+2,3)/2,ein=v=>v*v*v;
const lerp=(a,b,p)=>a+(b-a)*p;
// springs: sp = quick pop with a small overshoot; msp = slower, physical travel (damping .75)
const sp=k=>k<=0?0:k>=1?1:1-Math.exp(-9*k)*Math.cos(9*k);
const msp=u=>{if(u<=0)return 0;const z=.75,w=10,wd=w*Math.sqrt(1-z*z);return 1-Math.exp(-z*w*u)*(Math.cos(wd*u)+z*w/wd*Math.sin(wd*u))};
const fmt=v=>String(v).replace(/\B(?=(\d{3})+(?!\d))/g,'.');
const hex=c=>[1,3,5].map(i=>parseInt(c.slice(i,i+2),16));
const mixh=(a,b,p)=>{const A=hex(a),B=hex(b);return'#'+A.map((u,i)=>Math.round(u+(B[i]-u)*p).toString(16).padStart(2,'0')).join('')};
// timing of a cut between two cards (seconds around the boundary T)
const XL=.65,ML=.1,CW=1.6;   // exits start T-XL; morphs start T-ML; a morph (and its recount) lasts CW
function fit(){const s=Math.min(innerWidth/1080,innerHeight/1920)*(capture?1:.94);stage.style.transform=`translate(-50%,-50%) scale(${s})`}
function split(root){
  const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT),nodes=[];
  while(walker.nextNode())nodes.push(walker.currentNode);
  nodes.forEach(tn=>{
    const frag=document.createDocumentFragment();
    tn.textContent.split(/(\s+)/).forEach(tok=>{
      if(!tok)return;
      if(/^\s+$/.test(tok)){frag.appendChild(document.createTextNode(' '));return}
      const w=document.createElement('span');w.className='w';
      const wi=document.createElement('span');wi.className='wi';wi.textContent=tok;w.appendChild(wi);frag.appendChild(w)});
    tn.replaceWith(frag)});
}
const D=secs.map(el=>{
  const items=[...el.querySelectorAll('[data-in]')];
  items.forEach(n=>{
    if(n.matches('.lead,.note,.title,.giant')){split(n);n._w=[...n.querySelectorAll('.wi')];n._st=n.matches('.title,.giant')?.1:.05}
    n._top=!n.parentElement.closest('[data-in]');n._b=parseFloat(n.dataset.in);
    n._kind=n._w?'text':n.matches('.huge')?'hero':n.dataset.grow?'grow':n.matches('.mascot')?'mascot':'block';
  });
  return{el,inn:el.querySelector('.in'),items,top:items.filter(n=>n._top),pin:[],pout:[],kids:[]};
});
// layout position inside the stage, ignoring transforms
function lrect(n){let x=0,y=0,e=n;while(e&&e!==stage){x+=e.offsetLeft;y+=e.offsetTop;e=e.offsetParent}return{x,y,w:n.offsetWidth,h:n.offsetHeight}}
function ink(n){const rs=n._w.map(w=>lrect(w.parentElement));const x=Math.min(...rs.map(r=>r.x)),y=Math.min(...rs.map(r=>r.y));
  return{x,y,w:Math.max(...rs.map(r=>r.x+r.w))-x,h:Math.max(...rs.map(r=>r.y+r.h))-y}}
const cen=r=>[r.x+r.w/2,r.y+r.h/2];
// elements that play the same role in two cards in a row travel from one to the other
function keys(d){
  const m={},T=d.top,tx=T.filter(n=>n._kind==='text');
  if(tx[0])m.head=tx[0];
  const s=T.find(n=>n.matches('.title.accent'));if(s&&s!==m.head)m.sub=s;
  const g=T.find(n=>n.matches('.giant'));if(g)m.giant=g;
  const h=T.find(n=>n._kind==='hero');if(h)m.hero=h;
  T.filter(n=>n.matches('.tile')).forEach((n,i)=>m['t'+i]=n);
  const L=d.el.querySelector('.list');if(L)T.filter(n=>n.matches('.rank')&&L.contains(n)).forEach((n,i)=>m['r'+i]=n);
  return m;
}
function measure(){
  D.forEach(d=>{
    d.items.forEach(n=>{
      n._h=n.offsetHeight;n._fs=parseFloat(getComputedStyle(n).fontSize);
      if(n._kind==='text'){n._r=ink(n);const bx=lrect(n),c=cen(n._r);n.style.transformOrigin=`${c[0]-bx.x}px ${c[1]-bx.y}px`}
      else n._r=lrect(n);
      if(n._kind==='block'){
        n._kids=n.matches('.tile')?[...n.children]:n.matches('.rank')?[...n.children].filter(k=>!k.matches('.track')):[];
        n._kids.forEach(k=>{k._h=k.offsetHeight;k.style.transformOrigin='0 0'});
        n._fill=n.querySelector('.track i');if(n._fill)n._fw=parseFloat(n._fill.style.width);
      }
    });
    d.keys=keys(d);
  });
  for(let j=1;j<D.length;j++){
    const A=D[j-1].keys,B=D[j].keys;
    for(const k in B){
      const a=A[k],b=B[k];if(!a||b._b>2)continue;
      // a line of text only travels a short way; far apart, it leaves in place and the new one rises in place
      if(a._kind==='text'){const ca=cen(a._r),cb=cen(b._r);if(Math.hypot(ca[0]-cb[0],ca[1]-cb[1])>260)continue}
      b._pin=a;a._pout=b;D[j].pin.push(b);D[j-1].pout.push(a);
      if(b._kind==='block'){b.querySelectorAll('[data-in]').forEach(c=>c._pinKid=true);D[j].kids.push(...b._kids)}
      if(a._kind==='block')D[j-1].kids.push(...a._kids);
    }
  }
  D.forEach(d=>{
    d.hasIn=d.pin.length>0;d.xs=d.top.filter(n=>!n._pout);
    // what arrives fresh waits until the travelling pieces have landed
    d.items.forEach(n=>{n._e=n._pin?-1:n._pinKid?.1:d.hasIn?Math.max(n._b,.45):n._b});
  });
}
// slot: the element slides out of (or into) its own box, clipped at that box's edge, like text behind a mask.
// d>0 rises from below (clipped at the bottom edge); d<0 leaves upwards (clipped at the top edge).
function slot(n,d,fromBelow,pre=''){
  if(Math.abs(d)<.05){n.style.transform=pre;n.style.clipPath='';n.style.visibility='';return}
  const h=n._h;n.style.visibility=(d>=h||-d>=h+120)?'hidden':'';   // fully behind its edge: not drawn at all
  n.style.transform=`${pre} translateY(${d.toFixed(2)}px)`;
  n.style.clipPath=fromBelow
    ?`polygon(-900px -900px,calc(100% + 900px) -900px,calc(100% + 900px) ${(h-d).toFixed(2)}px,-900px ${(h-d).toFixed(2)}px)`
    :`polygon(-900px ${(-d).toFixed(2)}px,calc(100% + 900px) ${(-d).toFixed(2)}px,calc(100% + 900px) ${h+120}px,-900px ${h+120}px)`;   // the shadow leaves with its box
}
const wordsIn=(n,u,lag)=>n._w.forEach((w,i)=>w.style.transform=`translateY(${((1-sp(clamp((u-lag-i*n._st)/.8)))*118).toFixed(2)}%)`);
const wordsOut=(n,u)=>n._w.forEach((w,i)=>w.style.transform=`translateY(${(-118*ein(clamp((u-i*.012)/.28))).toFixed(2)}%)`);
function bounce(x){const a=7.5625,b=2.75;if(x<1/b)return a*x*x;if(x<2/b)return a*(x-=1.5/b)*x+.75;if(x<2.5/b)return a*(x-=2.25/b)*x+.9375;return a*(x-=2.625/b)*x+.984375}
function mascotIn(n,lt,e){
  const settle=clamp((lt-e-1.1)/.6),bob=Math.sin(lt*2.4)*9*settle,rot=Math.sin(lt*1.7)*2.5*settle;
  let y,sx=1,sy=1;
  if(n.matches('.small'))y=(1-sp(clamp((lt-e)/.9)))*700;          // hops up from below the frame
  else{                                                               // drops from above and bounces on its spot
    const k=clamp((lt-e)/1.1);y=-(1-bounce(k))*1100;
    const sq=[[.364,.16],[.727,.08],[.909,.04]].reduce((s,[p,a])=>s+a*Math.exp(-Math.abs(k-p)*40),0);sx=1+sq;sy=1-sq;
  }
  n.style.transformOrigin='50% 100%';n.style.clipPath='';
  n.style.transform=`translateY(${(y+bob).toFixed(2)}px) rotate(${rot.toFixed(2)}deg) scale(${sx.toFixed(3)},${sy.toFixed(3)})`;
}
function mascotOut(n,x){   // crouch, then jump out of the top of the frame
  const c=x<.25?Math.sin(x/.25*Math.PI)*.14:0,l=clamp((x-.25)/.75),y=-1500*Math.pow(l,1.8);
  n.style.transform=`translateY(${y.toFixed(2)}px) scale(${(1+c-l*.06).toFixed(3)},${(1-c+l*.1).toFixed(3)})`;
}
function base(n,lt){
  if(n._top){n.style.visibility='';n.classList.remove('ghost')}
  const e=n._e;
  switch(n._kind){
    case'text':n.style.transform='';wordsIn(n,lt,e);break;
    case'hero':n.textContent=fmt(n._pin?+n.dataset.count:Math.round(+n.dataset.count*eq(clamp((lt-e)/Math.max(.9,1.55-e)))));
      slot(n,(1-sp(clamp((lt-e)/.8)))*n._h*1.05,true);break;
    case'grow':{const g=sp(clamp((lt-e)/.9));n.style.transform=n.dataset.grow==='y'?`scaleY(${g})`:`scaleX(${g})`;break}
    case'mascot':mascotIn(n,lt,e);break;
    default:
      if(n.dataset.count)n.textContent=fmt(Math.round(+n.dataset.count*eq(clamp((lt-e)/1.3))));
      if(n._top)slot(n,(1-sp(clamp((lt-e)/.8)))*n._h*1.05,true);
  }
}
const rectAt=(a,b,m)=>({x:lerp(a.x,b.x,m),y:lerp(a.y,b.y,m),w:lerp(a.w,b.w,m),h:lerp(a.h,b.h,m)});
function boxTo(n,R){
  const r=n._r,sx=R.w/r.w,sy=R.h/r.h;
  n.style.transformOrigin='0 0';n.style.clipPath='';
  n.style.transform=`translate(${(R.x-r.x).toFixed(2)}px,${(R.y-r.y).toFixed(2)}px) scale(${sx.toFixed(4)},${sy.toFixed(4)})`;
  return`scale(${(1/sx).toFixed(4)},${(1/sy).toFixed(4)})`;   // keeps the contents at their own size
}
function lineTo(n,a,b,m){   // a line of text travels from a's place to b's, growing or shrinking like the type
  const ca=cen(a._r),cb=cen(b._r),c=cen(n._r),k=lerp(a._fs,b._fs,m)/n._fs;
  n.style.transform=`translate(${(lerp(ca[0],cb[0],m)-c[0]).toFixed(2)}px,${(lerp(ca[1],cb[1],m)-c[1]).toFixed(2)}px) scale(${k.toFixed(4)})`;
}
function morphIn(n,u,m){
  const a=n._pin;n.style.visibility=u<0?'hidden':'';if(u<0)return;
  if(n._kind==='text'){lineTo(n,a,n,m);wordsIn(n,u,.24+a._w.length*.012);return}   // new words only after the old ones are out
  if(n._kind==='hero'){   // the same big number recounts to its new value while it moves
    n.textContent=fmt(Math.round(lerp(+a.dataset.count,+n.dataset.count,eq(clamp(u/CW)))));
    const r=lrect(n),c=cen(r),ca=cen(a._r),cb=cen(n._r),k=lerp(a._fs,n._fs,m)/n._fs;
    n.style.clipPath='';n.style.transformOrigin='50% 50%';
    n.style.transform=`translate(${(lerp(ca[0],cb[0],m)-c[0]).toFixed(2)}px,${(lerp(ca[1],cb[1],m)-c[1]).toFixed(2)}px) scale(${k.toFixed(4)})`;return}
  const pre=boxTo(n,rectAt(a._r,n._r,m));
  n._kids.forEach((k,i)=>{
    slot(k,(1-sp(clamp((u-.34-i*.06)/.7)))*k._h*1.05,true,pre);
    if(k.dataset.count)k.textContent=fmt(Math.round(+k.dataset.count*eq(clamp((u-.34)/1.1))));
  });
  if(n._fill)n._fill.style.transform=`scaleX(${lerp(a._fw?a._fw/n._fw:0,1,m).toFixed(4)})`;   // the bar stretches to its new length
}
function morphOut(n,u,m){
  const b=n._pout;if(u<0)return;
  if(n._kind==='text'){lineTo(n,n,b,m);wordsOut(n,u);return}
  if(n._kind==='hero'){n.style.visibility='hidden';return}
  n.classList.add('ghost');const pre=boxTo(n,rectAt(n._r,b._r,m));
  n._kids.forEach((k,i)=>slot(k,-ein(clamp((u-i*.04)/.28))*k._h*1.05,false,pre));
}
function exits(d,t,Tn){   // what has no partner in the next card leaves through its own top edge, top to bottom
  const L=d.xs,st=Math.min(.035,.18/Math.max(1,L.length));
  L.forEach((n,i)=>{
    const x0=n.dataset.out?Tn-parseFloat(n.dataset.out):Tn-XL+i*st;if(t<=x0)return;
    switch(n._kind){
      case'text':if(n.dataset.sink)n._w.forEach((w,k)=>w.style.transform=`translateY(${(118*ein(clamp((t-x0-k*.012)/.28))).toFixed(2)}%)`);else wordsOut(n,t-x0);break;   // the cover title gives way under Clawd
      case'grow':{const g=1-ein(clamp((t-x0)/.3));n.style.transform=n.dataset.grow==='y'?`scaleY(${g})`:`scaleX(${g})`;break}
      case'mascot':mascotOut(n,clamp((t-x0)/.6));break;
      default:slot(n,-ein(clamp((t-x0)/.3))*(n._h+130),false);   // far enough that its shadow leaves too
    }
  });
}
function renderScene(j,t){
  const d=D[j],lt=t-starts[j],Tn=j+1<D.length?starts[j+1]:1e9,uIn=t-(starts[j]-ML),win=d.hasIn&&uIn<CW;
  d.kids.forEach(k=>{k.style.transform='';k.style.clipPath='';k.style.visibility=''});
  d.items.forEach(n=>{if(!(win&&(n._pin||n._pinKid)))base(n,lt)});
  if(win){const m=msp(uIn);d.pin.forEach(n=>morphIn(n,uIn,m))}
  if(t>Tn-XL){const u=t-(Tn-ML),m=msp(u);exits(d,t,Tn);d.pout.forEach(n=>morphOut(n,u,m))}
}
function background(t){   // one backdrop for the whole story: colours blend and shapes glide between cards
  let j=starts.length-1;while(j>0&&starts[j]-.5>t)j--;
  const p=j>0?io(clamp((t-(starts[j]-.5))/1.3)):1,a=SC[Math.max(0,j-1)],b=SC[j];
  const accent=mixh(a.accent,b.accent,p),sec=mixh(a.second,b.second,p);
  bgl.style.cssText=`--accent:${accent};--b:${sec};--d1:${mixh(sec,'#07070b',.55)};--d2:${mixh(sec,'#07070b',.84)}`;
  shapes.forEach((n,k)=>{
    const A=a.shapes[k],B=b.shapes[k],bs=+n.dataset.base,amp=+n.dataset.amp,sv=+n.dataset.sp,ph=+n.dataset.ph,spin=+n.dataset.spin;
    const x=lerp(A[0],B[0],p)+Math.sin(t*sv+ph)*amp,y=lerp(A[1],B[1],p)+Math.cos(t*sv*.8+ph)*amp,s=lerp(A[2],B[2],p)/bs;
    n.style.transform=`translate(${(x-bs/2).toFixed(2)}px,${(y-bs/2).toFixed(2)}px) rotate(${(spin*t+ph*20).toFixed(2)}deg) scale(${(s*(1+.04*Math.sin(t*1.3+ph))).toFixed(4)})`;
  });
  return accent;
}
function render(t){
  t=Math.max(0,Math.min(TOTAL-.001,t));
  let i=starts.length-1;while(starts[i]>t)i--;
  const accent=background(t);
  secs.forEach((e,k)=>{
    const on=t>=starts[k]-XL&&(k+1>=starts.length||t<starts[k+1]+.9);
    e.style.visibility=on?'visible':'hidden';
    if(on){e.style.setProperty('--accent',accent);renderScene(k,t)}
  });
  clawd(t);
  const f=Math.floor(t*12);
  grain.style.transform=`translate(${((Math.sin(f*12.9898)*43758.5453)%1)*40}px,${((Math.sin(f*78.233)*12345.678)%1)*40}px)`;
  fills.forEach((f2,k)=>f2.style.transform=`scaleX(${k<i?1:k>i?0:(t-starts[i])/SC[i].seconds})`);
}

// Clawd lives in the whole story. He walks the strip under the content (content ends at y=1690), hops between cards
// with the cut's whoosh, and lands on the tokens card with the impact. Pure function of t, like everything else.
const CWS=[...document.querySelectorAll('#clawd .cw')],FLOOR=1810,BH=90,BEAT=.5;
const PLANS={
  cover:{x:540},                                                    // cae sobre el título
  milestones:{x:540,x1:900,act:'walk',w0:.9,w1:4.8},                // camina mientras aparecen los hitos
  prompts:{x:540,act:'cheer',at:[1.5],look:[0,-1]},                 // salta cuando cae el número
  hours:{x:850,act:'sleepy'},                                       // de madrugada
  months:{x:850,x1:'peak',act:'walk',w0:.8,w1:1.9,look:[0,-1]},     // va hasta debajo del mes pico
  record:{x:540,act:'cheer',at:[1.5,1.85,2.2],look:[0,-1]},
  streak:{x:290,act:'run',look:[1,0]},
  tokens:{x:770,act:'drop',look:[-.7,-1]},                          // aterriza con el golpe
  models:{x:770,look:[-.8,-.8]},
  commits:{x:540,act:'nod',look:[0,-1]},
  tools:{x:250,act:'busy'},
  agents:{x:540,act:'clones',look:[0,-.3]},                         // dos copias suyas salen de atrás
  topics:{x:260,act:'read'},
  methods:{x:830,look:[-.7,-.9]},
  plugin:{x:540,act:'cheer',at:[.6],look:[0,-1]},
  summary:{x:540,act:'cheer',at:[.9,1.25,1.6],look:[0,0]},
};
const PLAN=KEYS.map(k=>PLANS[k]||{x:540});
let ground0=0,peakX=540,lowest=[];
function clawdMeasure(){
  const ti=D[0].el.querySelector('.title');ground0=lrect(ti._w[0].parentElement).y+ti._fs*.27;   // the cap line of the title
  const pk=KEYS.includes('months')?D[KEYS.indexOf('months')].el.querySelector('.col.peak'):null;if(pk){const r=lrect(pk);peakX=r.x+r.w/2}
  lowest=D.map(d=>Math.max(0,...d.top.map(n=>n._r.y+n._r.h)));
}
const sm=p=>p*p*(3-2*p);
const endX=i=>PLAN[i].x1==='peak'?peakX:(PLAN[i].x1??PLAN[i].x);
const capH=(a,b,H)=>Math.max(0,Math.min(H,FLOOR-BH-Math.max(lowest[a]||0,lowest[b]||0)-24));   // never up into content
const landSq=(u,a)=>u<0?0:a*Math.exp(-8*u)*Math.cos(18*u);
function jump(u,dur,H){            // u: seconds from take-off -> [height, squash]
  if(u<-.1||u>dur+.7)return[0,0];
  if(u<0)return[0,.14*Math.sin(Math.PI*(u+.1)/.1)];                       // crouch
  if(u<dur){const p=u/dur;return[H*4*p*(1-p),-.1*Math.sin(Math.PI*p)]}  // in the air, stretched
  return[0,landSq(u-dur,.22)];                                            // lands and wobbles
}
function coverDip(t){              // the title gives a little under his feet each time he lands
  let d=0;[[.364,14],[.727,7],[.909,3.5]].forEach(([p,a])=>{const u=t-(.9+1.1*p);if(u>0)d+=a*Math.exp(-8*u)*Math.sin(18*u)});return d;
}
const hopAt=k=>k===DROP_I?starts[k]-.45:starts[k]-.275;   // air time .45 s: apex on the whoosh, or landing on the impact
function act(i,lt,t){
  const P=PLAN[i],o={x:P.x,h:0,sq:.025*Math.sin(Math.PI*t/BEAT),look:P.look||[0,0],open:1,wide:1};
  switch(P.act){
    case'walk':{const dx=endX(i)-P.x,n=Math.max(1,Math.round(Math.abs(dx)/70)),k=clamp((lt-P.w0)/(P.w1-P.w0))*n,s=Math.min(n-1,Math.floor(k)),p=k-s;
      o.x=P.x+dx*(s+sm(p))/n;
      if(lt>P.w0&&lt<P.w1){o.gait=k/2;o.h=8*Math.sin(Math.PI*p);o.sq=p<.15?.06*(1-p/.15):-.04*Math.sin(Math.PI*p);o.look=[Math.sign(dx),0]}break}
    case'cheer':P.at.forEach(a=>{const[h,q]=jump(lt-a,.32,capH(i,i,60));o.h+=h;o.sq+=q});o.arms=clamp(o.h/18);break;
    case'sleepy':o.open=.38+.06*Math.sin(lt*2.1);o.look=[0,.6];o.sq+=.04*Math.sin(lt*2.2);break;
    case'run':if(lt>.6&&lt<3.2){o.gait=(lt-.6)/.5;o.h=8*Math.abs(Math.sin(Math.PI*(lt-.6)/.25));o.sq=o.h<2?.05:-.02;o.arms=.35}break;
    case'drop':o.wide=1+.4*Math.exp(-2.2*Math.max(0,lt));break;
    case'nod':o.sq+=.07*Math.pow(Math.max(0,Math.cos(2*Math.PI*t/BEAT)),6);break;
    case'busy':{o.look=[Math.tanh(4*Math.sin(2*Math.PI*lt/1.4)),-.3];const w=Math.sin(2*Math.PI*lt*3.2);o.al=-6*Math.max(0,w);o.ar=-6*Math.max(0,-w);break}   // tapping away
    case'read':{const f=(lt%1.8)/1.8;o.look=[-.8+1.6*sm(clamp(f/.85)),.5];break}
  }
  const b=(t+i*.77)%3.3;if(b<.14&&P.act!=='sleepy')o.open*=1-.92*Math.sin(Math.PI*b/.14);
  return o;
}
function mainState(t){
  let i=starts.length-1;while(starts[i]>t)i--;
  const T1=starts[1],f0=T1-.2,fd=.52;   // the title sinks first; he hangs a beat, looks down, then falls
  if(t<f0){                        // cover: drops from above and bounces on the title
    const k=clamp((t-.9)/1.1),g=ground0+coverDip(t);
    const sq=[[.364,.24],[.727,.12],[.909,.06]].reduce((s,[p,a])=>s+(k>=p?landSq((k-p)*1.1,a):0),0);
    const b=(t+1.3)%3.3,open=b<.14?1-.92*Math.sin(Math.PI*b/.14):1;
    const down=t>T1-.45;return{x:540,y:g-(1-bounce(k))*1100,ground:down?FLOOR:g,s:1.29,sq,arms:k<.364||down?1:0,look:[0,down?1:k<1?-.6:0],open:down?1:open,wide:down?1.2:1};
  }
  if(t<f0+fd){                     // steps off the title and falls to the strip below, growing smaller with distance
    const u=t-f0,p=u/fd;
    return{x:540,y:ground0+(FLOOR-ground0)*p*p,ground:FLOOR,s:lerp(1.29,1,p),sq:-.08,arms:1,look:[0,.7],open:1,wide:1.15};
  }
  if(i===0)i=1;
  const lt=t-starts[i],o=act(i,lt,t);
  if(i+1<starts.length&&t>=hopAt(i+1)-.1){   // hop to the next card's spot
    const u=t-hopAt(i+1),[h,q]=jump(u,.45,capH(i,i+1,i+1===7?110:90)),xa=endX(i),xb=PLAN[i+1].x;
    return{...o,gait:undefined,al:0,ar:0,arms:u>0&&u<.45?.8:0,x:lerp(xa,xb,sm(clamp(u/.45))),y:FLOOR-h,ground:FLOOR,s:1,sq:q,look:[Math.sign(xb-xa)*.8,u<.2?-.3:.3]};
  }
  let sq=o.sq;
  if(i===1)sq+=landSq(t-(f0+fd),.3);
  else{const u=t-hopAt(i)-.45;if(u>=0&&u<.7)sq+=landSq(u,i===7?.34:.22)}
  return{...o,y:FLOOR-o.h,ground:FLOOR,s:1,sq};
}
function drawCw(el,st){
  const h=st.ground-st.y;
  el.style.transform=`translate(${st.x.toFixed(2)}px,${st.ground.toFixed(2)}px)`;
  el.children[0].style.transform=`scale(${(st.s*(1-.55*clamp(h/240))).toFixed(4)})`;   // the shadow tightens as he rises
  el.children[1].style.transform=`translateY(${(-h).toFixed(2)}px) scale(${(st.s*(1+st.sq)).toFixed(4)},${(st.s*(1-st.sq)).toFixed(4)})`;
  const q=el.children[1].children,up=-18*(st.arms||0);
  q[1].style.transform=`translateY(${(up+(st.al||0)).toFixed(2)}px)`;q[2].style.transform=`translateY(${(up+(st.ar||0)).toFixed(2)}px)`;
  const g=st.gait==null?0:Math.sin(2*Math.PI*st.gait),la=(-7*Math.max(0,g)).toFixed(2),lb=(-7*Math.max(0,-g)).toFixed(2);
  q[3].style.transform=q[5].style.transform=`translateY(${la}px)`;q[4].style.transform=q[6].style.transform=`translateY(${lb}px)`;
  const eye=`translate(${(st.look[0]*5).toFixed(2)}px,${(st.look[1]*4).toFixed(2)}px) scale(${st.wide.toFixed(3)},${(st.wide*st.open).toFixed(3)})`;
  q[7].style.transform=q[8].style.transform=eye;
}
function clawd(t){
  const m=mainState(t);drawCw(CWS[2],m);
  const ag=KEYS.indexOf('agents'),lt=ag<0?-1:t-starts[ag],on=ag>=0&&t>=starts[ag]&&lt>.75&&lt<3.4;   // two smaller copies come out from behind him and go back
  [-1,1].forEach((side,k)=>{
    const el=CWS[k];el.style.visibility=on?'':'hidden';if(!on)return;
    const out=sm(clamp((lt-.8)/.5)),back=sm(clamp((lt-2.85)/.5)),moving=(lt<1.3||lt>2.85);
    const h=moving?12*Math.abs(Math.sin(Math.PI*(lt-.9)/.3)):9*Math.max(0,Math.sin(2*Math.PI*t/BEAT+(side>0?Math.PI:0)));
    const b=(t+k*1.1)%2.9,open=b<.14?1-.92*Math.sin(Math.PI*b/.14):1;
    drawCw(el,{gait:moving?(lt-.9)/.3:undefined,x:m.x+side*215*out*(1-back),y:FLOOR-h,ground:FLOOR,s:.58,sq:h<1.5?.05:-.03,look:[side*(moving?(back>0?-1:1):.3),-.4],open,wide:1});
  });
  const c=D[0].el.querySelector('.center');c.style.transform=t<starts[1]?`translateY(${coverDip(t).toFixed(2)}px)`:'';
}
const au=document.getElementById('au'),go=document.getElementById('go');
let t=0,playing=false,last=null,lastA=-1;
// The clock drives the picture; the audio only corrects it while it is really advancing (a stalled or blocked audio
// element used to freeze the whole story on its first frame).
function tick(now){if(last!==null&&playing){t+=(now-last)/1000;if(au.readyState>1&&!au.paused){const a=au.currentTime;if(a>lastA+1e-3&&Math.abs(a-t)>.15)t=a;lastA=a}if(t>=TOTAL){t=TOTAL;playing=false}render(t)}last=now;requestAnimationFrame(tick)}
const seek=v=>{t=Math.max(0,Math.min(TOTAL,v));lastA=-1;try{au.currentTime=t}catch(e){}render(t)};
const play=on=>{playing=on;on?au.play().catch(()=>{}):au.pause()};
const start=()=>{go.style.display='none';seek(0);play(true)};go.onclick=start;window.start=start;
const cur=()=>{let i=starts.length-1;while(i>0&&starts[i]>t)i--;return i};
const prevScene=()=>seek(starts[Math.max(0,cur()-1)]),nextScene=()=>seek(starts[Math.min(starts.length-1,cur()+1)]);
const toggle=()=>{go.style.display='none';if(t>=TOTAL){seek(0);play(true)}else play(!playing)};
document.getElementById('prev').onclick=prevScene;document.getElementById('next').onclick=nextScene;
document.getElementById('play').onclick=toggle;document.getElementById('again').onclick=start;
addEventListener('keydown',e=>{if(e.key==='ArrowLeft')prevScene();if(e.key==='ArrowRight')nextScene();if(e.key===' '){e.preventDefault();toggle()}});
addEventListener('resize',fit);fit();
window.TOTAL=TOTAL;window.render=render;
window.ready=Promise.race([Promise.all([document.fonts.load('800 100px Unbounded'),document.fonts.load('600 40px Figtree')]).then(()=>document.fonts.ready).catch(()=>{}),new Promise(r=>setTimeout(r,3000))]);   // offline: go on with fallback fonts
window.ready.then(()=>{
  D.forEach(d=>d.el.querySelectorAll('.huge').forEach(n=>{n.style.fontSize='';const w=d.inn.clientWidth;if(n.scrollWidth>w)n.style.fontSize=(250*w/n.scrollWidth*.97)+'px'}));
  measure();clawdMeasure();
  if(q.has('t')){playing=false;seek(parseFloat(q.get('t')))}else{render(0);if(!capture)requestAnimationFrame(tick)}
});
"""

meta = json.dumps([{"key": s["key"], "accent": s["accent"], "second": s["second"], "seconds": s["seconds"], "shapes": backdrop(i)}
                   for i, s in enumerate(scenes)])
sections = "".join(
    f'<section class="scene" style="--accent:{s["accent"]};--b:{s["second"]};--d1:{mixc(s["second"], "#07070b", .55)};--d2:{mixc(s["second"], "#07070b", .84)}">'
    f'<div class="in">{s["body"]}</div></section>' for i, s in enumerate(scenes))
page = (
    '<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Mi Claude Wrapped</title>'
    '<link href="https://fonts.googleapis.com/css2?family=Unbounded:wght@600;700;800&family=Figtree:wght@500;600;700;800&display=block" rel="stylesheet">'
    f"<style>{CSS}</style></head><body><div id=stage><div id=bgl><div class=bg></div>{shapes_html()}</div>{sections}<div id=clawd><div class=cw><i class=cs></i><div class=cb><b class=bd></b><b class=al></b><b class=ar></b><b class=l1></b><b class=l2></b><b class=l3></b><b class=l4></b><b class=e1></b><b class=e2></b></div></div><div class=cw><i class=cs></i><div class=cb><b class=bd></b><b class=al></b><b class=ar></b><b class=l1></b><b class=l2></b><b class=l3></b><b class=l4></b><b class=e1></b><b class=e2></b></div></div><div class=cw><i class=cs></i><div class=cb><b class=bd></b><b class=al></b><b class=ar></b><b class=l1></b><b class=l2></b><b class=l3></b><b class=l4></b><b class=e1></b><b class=e2></b></div></div></div><div id=vig></div><div id=grain></div>"
    f"<div id=bars>{'<span><i></i></span>' * len(scenes)}</div>"
    f'<img class="spark" src="{img("spark.png")}"><div class="tag">Wrapped {year}</div>'
    "</div><audio id=au src=soundtrack.wav preload=auto></audio><button id=go>Reproducir con sonido</button>"
    "<div id=ui><button id=prev>Anterior</button><button id=play>Pausa / Seguir</button><button id=next>Siguiente</button><button id=again>De nuevo</button></div>"
    f"<script>{JS.replace('__SC__', meta).replace('__DROP__', str(DROP_I))}</script></body></html>"
)
with open(os.path.join(HERE, "wrapped.html"), "w", encoding="utf-8") as f:
    f.write(page)
total_seconds = sum(s["seconds"] for s in scenes)
starts, acc = [], 0
for s in scenes:
    starts.append(round(acc + s["seconds"] - 0.9, 2))
    acc += s["seconds"]
json.dump({"stills": starts, "seconds": round(total_seconds, 2), "cards": [s["seconds"] for s in scenes], "keys": KEYS,
           "drop": DROP_I, "milestones": len(steps) if "milestones" in KEYS else 0, "milestone_gap": MS_GAP},
          open(os.path.join(HERE, "timing.json"), "w"))
print("tarjetas:", len(scenes), "|", " ".join(KEYS), "| duración:", round(total_seconds, 1), "s")
