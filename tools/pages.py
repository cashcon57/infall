"""Turns content/ into the pages. Called by showcase.py; nothing here is edited by hand after a change of content."""
import datetime, hashlib, html, json, re

KIND = {"engine": "In engine", "mockup": "Mock-up, not in the game", "goal": "Goal, not in the game", "old": "Old version in Godot"}
KIND_SHORT = {"engine": "In engine", "mockup": "Mock-up", "goal": "Goal", "old": "Old version"}
PAGES = [("index", "Now"), ("gallery", "Gallery"), ("progress", "Progress"), ("then", "Then and now"), ("issues", "Issues"), ("roadmap", "Roadmap"), ("numbers", "Numbers"), ("credits", "Credits")]
PRIO = ["critical", "high", "medium", "low"]
STATE = {"open": "Open", "in work": "In progress", "solved": "Solved"}
MARK = {"new": "New", "fixed": "Fixed", "better": "Better", "work": "In work"}
WHERE = {"game": "In the game", "test": "In a test", "unseen": "Not seen on screen yet", "render": "Made outside the engine, not in the game",
         "trailer": "Trailer, not gameplay", "old": "Old version in Godot"}
AREAS = {"graphics": "Graphics", "performance": "Performance", "tools": "Tools and tests"}      # besides the systems
AREA_OF = {"physics": "effects", "combat and controls": "combat", "people and animation": "people", "stellar bodies and awe": "sky", "atmosphere": "effects"}
TARGETS = [(33.3, "30 fps", "Beauty mode"), (25.0, "40 fps", "Balanced mode"), (16.7, "60 fps", "Fast mode")]
x = html.escape


def day(s, year=True):
    d = datetime.date.fromisoformat(s)
    return f"{d:%B} {d.day}" + (f", {d.year}" if year else "")


def clock(t):
    h, m = t.split(":")
    return f"{int(h) % 12 or 12}:{m} {'AM' if int(h) < 12 else 'PM'}"


def when(e):
    return f'<time datetime="{e["date"]}T{e["time"]}">{day(e["date"])}, {clock(e["time"])}</time>'


def tag(kind, short=False):
    return f'<span class="tag {kind}">{(KIND_SHORT if short else KIND)[kind]}</span>'


def img(e, sizes, eager=False, cls="", veil=True):
    p = e["picture"]
    src = [f"pics/{p['name']}-{w}.webp" for w in p["widths"]]
    srcset = ", ".join(f"{s} {w}w" for s, w in zip(src, p["widths"]))
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    base = f'width="{p["w"]}" height="{p["h"]}"' + (f' class="{cls}"' if cls else "")
    if e.get("sensitive") and veil:
        return (f'<img {base} {load} src="pics/{p["name"]}-veil.webp" alt="Blurred: a picture of wounds" '
                f'data-src="{src[0]}" data-srcset="{srcset}" data-alt="{x(e["alt"])}" sizes="{sizes}">')
    return f'<img {base} {load} src="{src[0]}" srcset="{srcset}" sizes="{sizes}" alt="{x(e["alt"])}">'


def veil(big):
    return (f'<div class="veil"><p>This image shows graphic wounds.</p>'
            f'<button type="button" data-unveil>Show it</button><noscript><a href="{big}">Open the picture</a></noscript></div>')


def big(e):
    return f"pics/{e['picture']['name']}-{e['picture']['widths'][-1]}.webp"


def figure(e, sizes, eager=False):
    s = e.get("sensitive")
    inner = img(e, sizes, eager)
    inner = f'<div class="pic" data-picture="{big(e)}">{inner}{veil(big(e))}</div>' if s else f'<a class="pic" href="{big(e)}">{inner}</a>'
    if e.get("video"):
        v = e["video"]
        inner = (f'<video controls muted playsinline preload="none" width="{v["w"]}" height="{v["h"]}" poster="{big(e)}" aria-label="{x(e["alt"])}">'
                 f'<source src="clips/{v["name"]}.mp4" type="video/mp4"></video>')
    p = e["picture"]
    limit = f' style="max-width:{int(p["w"] * 1.3)}px"' if p["w"] < 1400 else f' style="--ratio:{p["w"] / p["h"]:.3f}"' if eager else ""
    return f'<figure{" class=sensitive" if s else ""}{limit}>{tag(e["kind"])}{inner}</figure>'


def shell(name, title, body, desc, stamp, top=""):
    nav = "".join(f'<li><a href="{"./" if n == "index" else n + ".html"}"{" aria-current=page" if n == name else ""}>{t}</a></li>' for n, t in PAGES)
    heading = "INFALL, a space game in the making" if name == "index" else f"{title}, INFALL"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{heading}</title>
<meta name="description" content="{x(desc)}">
<meta name="robots" content="noindex">
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#000000">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<link rel="icon" href="assets/icon.svg" type="image/svg+xml">
<link rel="preload" href="assets/fonts/archivo-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="css/site.css?{stamp}">
<script src="js/site.js?{stamp}" defer></script>
</head>
<body class="{name}">
<a class="skip" href="#main">Skip to the content</a>
<header class="bar"><a class="home" href="./">INFALL</a><nav aria-label="Pages"><ul>{nav}</ul></nav></header>
{top}<main id="main">
{body}
</main>
<footer>
<p>Built with Unreal Engine. Work in progress.</p>
<p class="dim">Unreal and Unreal Engine are trademarks or registered trademarks of Epic Games, Inc. in the United States of America and elsewhere. INFALL is an independent project. No cookies or tracking on this site.</p>
</footer>
</body>
</html>
"""


def pick_now(states):
    """The newest one marked `front`; else the newest of the most real kind."""
    front = [s for s in states if s.get("front")]
    if front:
        return front[-1]
    for kind in ("engine", "mockup", "old", "goal"):
        hits = [s for s in states if s.get("kind") == kind]
        if hits:
            return hits[-1]
    return states[-1]


def page_now(data, names, stamp):
    by = {i: [s for s in data["state"] if s["system"] == i] for i in names}
    shown = [(i, pick_now(v)) for i, v in by.items() if v]
    pictures = [(i, s) for i, s in shown if s.get("picture")]
    without = [(i, s) for i, s in shown if not s.get("picture")]
    (hi, hero), rest = pictures[0], pictures[1:]
    n = {k: sum(1 for _, s in pictures if s["kind"] == k) for k in KIND}
    openi = sum(1 for i in data["issue"] if i["state"] != "solved")
    letters = "".join(f'<span style="--n:{k}">{c}</span>' for k, c in enumerate("INFALL"))
    top = f"""<div class="stage">
<div class="hero">
<div class="hole" data-flow="assets/hero/flow.webp"><img src="assets/hero/hole.webp" srcset="assets/hero/hole-small.webp 1920w, assets/hero/hole.webp 3840w" sizes="(max-width: 700px) 200vw, 120vw" width="3840" height="1600" alt="" fetchpriority="high"></div>
<h1 aria-label="INFALL">{letters}</h1>
</div>
</div>
<div class="hook"><p class="lead">Your mother fell toward a black hole 31 years ago. Her messages are still arriving.</p>
<p>INFALL is a realistic, violent space game in early development. It is being built with Claude, an AI, which also updates this site. Here you can see what works, what is broken and what is planned.</p>
<p class="dim">The black hole above is calculated with the same code the game uses, but outside the engine. Its motion is added in the browser.</p></div>
<script src="js/hero.js?{stamp}" type="module"></script>
"""
    legend = f"""<section class="legend" aria-label="How to read the labels">
<p>Every image is labeled. {n["engine"]} of the {len(pictures)} areas shown here are running in Unreal.</p>
<dl>
<div><dt>{tag("engine", True)}</dt><dd>Screenshot from the Unreal Engine build.</dd></div>
<div><dt>{tag("mockup", True)}</dt><dd>Made outside the engine, mostly in Blender. Not in the game yet.</dd></div>
<div><dt>{tag("goal", True)}</dt><dd>Target look. Not in the game yet.</dd></div>
<div><dt>{tag("old", True)}</dt><dd>Version 0.1, made in Godot. No longer in development.</dd></div>
</dl>
</section>"""

    def block(i, s, first=False):
        more = f'<p class="more"><a href="then.html#{i}">See the previous version</a></p>' if sum(1 for q in by[i] if q.get("picture")) > 1 else ""
        sizes = "100vw" if first else "(min-width: 1000px) 66vw, 100vw"
        return f"""<article class="now{' first' if first else ''}" id="{i}">
{figure(s, sizes, first)}
<div class="words"><p class="system">{names[i]}</p><h2>{x(s["title"])}</h2><p>{x(s["text"])}</p><p class="dim">{when(s)}</p>{more}</div>
</article>"""
    none = "".join(f'<li id="{i}"><p class="system">{names[i]}</p><h3>{x(s["title"])}</h3><p>{x(s["text"])}</p><p class="nopic">No image yet</p></li>' for i, s in without)
    def newest(r):
        pic = None if r["stale"] else next((q for q in r["shots"] if not q.get("sensitive")), None)
        pic = f'<a class="thumb" href="progress.html#{r["id"]}" tabindex="-1" aria-hidden="true">{img(dict(pic, alt=""), "(min-width: 900px) 15rem, 40vw")}{tag(pic["kind"], True)}</a>' if pic else ""
        return (f'<li><div class="mark"><p class="st m-{r["mark"]}">{MARK[r["mark"]]}</p><time datetime="{r["date"]}T{r["time"]}">{day(r["date"], False)}, {clock(r["time"])}</time></div>'
                f'<div><h3><a href="progress.html#{r["id"]}">{x(r["title"])}</a></h3><p>{x(r["text"])}</p></div>{pic}</li>')
    latest = "".join(newest(r) for r in log_rows(data)[:3])
    latest = f'<section class="latest"><h2>Latest</h2><div><ol>{latest}</ol><p class="more"><a href="progress.html">See all progress</a></p></div></section>'
    body = latest + block(hi, hero, True) + legend + "".join(block(i, s) for i, s in rest)
    if none:
        body += f'<section class="without"><h2>No image yet</h2><ul>{none}</ul></section>'
    body += f'<p class="onward"><a href="issues.html">See {openi} open issues</a></p>'
    return shell("index", "Now", body, "Current state of INFALL, a realistic space game in development.", stamp, top)


# ---------------------------------------------------------------- the log: made from all entries, nobody writes it by hand
def log_rows(data):
    """What really changed, newest first. A milestone counts with its mark, an issue when it is solved, a state always,
    a card of the roadmap when it is in the game, or when it got a new picture on the way there.
    `shows` folds other entries into one, so that one thing stands there once; `before` is the older picture to compare with."""
    every = {e["id"]: e for kind in ("milestone", "card", "issue", "state") for e in data[kind]}
    folded = {i for v in data.values() for e in v for i in e.get("shows", [])}
    rows = []
    for kind in ("milestone", "state", "issue", "card"):
        for e in data[kind]:
            mark = e.get("mark") or {"state": "better" if e.get("before") else "new", "issue": "fixed", "card": "new" if e.get("state") == "in the game" else "work" if e.get("shown") and e["state"] != "idea" else "none"}.get(kind, "none")
            if mark == "none" or e["id"] in folded or (kind == "issue" and e["state"] != "solved"):
                continue
            at = {"issue": ("solved", "solved_time"), "card": ("date", "time") if e.get("state") == "in the game" else ("shown", "shown_time")}.get(kind, ("date", "time"))
            shots, twins, seen = [], [], set()
            for q in [e, *(every[i] for i in e.get("shows", []) if i in every)]:      # the same picture only once
                if q.get("picture"):
                    same = (q.get("alt") or q["id"], q["picture"]["w"], q["picture"]["h"])
                    (twins if same in seen else shots).append(q)
                    seen.add(same)
            k = shots[0].get("kind") if shots else ""
            where = e.get("where") or ("game" if e.get("build") and (kind != "card" or e["state"] == "in the game") else {"mockup": "render", "old": "old"}.get(k, "test"))
            rows.append({"id": e["id"], "from": kind, "mark": mark, "area": e.get("system") or AREA_OF.get(e.get("category"), e.get("category", "tools")),
                         "title": ("Fixed: " if kind == "issue" else "") + e["title"], "text": e["how"] if kind == "issue" else e["text"], "date": e.get(at[0]) or e["date"], "time": e.get(at[1]) or e["time"],
                         "where": where, "build": e.get("build"), "card": e["id"] if kind == "card" else e.get("card"), "release": bool(e.get("release")), "shots": shots, "twins": [q["id"] for q in twins], "before": every.get(e.get("before")),
                         "stale": kind == "issue" and bool(e.get("picture")) and not e.get("after")})
    return sorted(rows, key=lambda r: (r["date"], r["time"], r["release"]), reverse=True)


def where_text(r):
    return f'In the game since build {x(r["build"])}' if r["where"] == "game" and r["build"] else WHERE[r["where"]]


def shot(e, sizes, note=""):
    f = figure(e, sizes)
    return f.replace("</figure>", f"<figcaption>{note}</figcaption></figure>") if note else f


def page_progress(data, names, stamp):
    rows = log_rows(data)
    names = {**names, **AREAS}

    def media(r):
        if not r["shots"]:
            return ""
        rest = lambda qs: '<div class="shots">' + "".join(shot(q, "(min-width: 900px) 20vw, 50vw", x(q["title"])) for q in qs) + "</div>" if qs else ""
        if r["before"] and r["before"].get("picture"):
            old, new = r["before"], r["shots"][0]
            half = "(min-width: 900px) 38vw, 100vw"
            return (f'<div class="twin">{shot(old, half, f"Before, {day(old['date'], False)}, {clock(old['time'])}")}'
                    f'{shot(new, half, "After")}</div>{rest(r["shots"][1:])}')
        main, more = r["shots"][0], r["shots"][1:]
        if r["stale"] and more:      # the picture of an issue shows the fault, the first one it points to shows the result
            return (f'<div class="twin">{shot(main, "(min-width: 900px) 38vw, 100vw", "Before the fix")}'
                    f'{shot(more[0], "(min-width: 900px) 38vw, 100vw", "After")}</div>')
        out = shot(main, "(min-width: 900px) 60vw, 100vw", "Before the fix. There is no picture of the result yet." if r["stale"] else "")
        return out + rest(more)
    days = {}
    for r in rows:
        days.setdefault(r["date"], []).append(r)
    out = ""
    for d, rs in days.items():
        items = "".join(f"""<li class="entry{' release' if r["release"] else ''}" id="{r["id"]}" data-mark="{r["mark"]}" data-area="{r["area"]}" data-pics="{int(bool(r["shots"]))}">
<div class="mark"><time datetime="{r["date"]}T{r["time"]}">{clock(r["time"])}</time><p class="st m-{r["mark"]}">{MARK[r["mark"]]}</p><p class="dim">{names[r["area"]]}<br>{where_text(r)}</p></div>
<div class="body"><h3>{x(r["title"])}</h3><p>{x(r["text"])}</p>{media(r)}{f'<p class="more"><a href="roadmap.html#card={r["card"]}">On the roadmap</a></p>' if r["card"] else ""}</div></li>""" for r in rs)
        out += f'<section class="day"><h2><time datetime="{d}">{day(d)}</time></h2><ol>{items}</ol></section>'
    used = [i for i in names if any(r["area"] == i for r in rows)]
    n = {m: sum(1 for r in rows if r["mark"] == m) for m in MARK}
    chip = lambda f, v, t, c, on=False: f'<button type="button" data-f="{f}" data-v="{v}" aria-pressed="{str(on).lower()}">{t} <span class="count">{c}</span></button>'
    chips = chip("", "", "All", len(rows), True) + "".join(chip("mark", m, MARK[m], n[m]) for m in MARK if n[m]) + chip("pics", "1", "With pictures", sum(1 for r in rows if r["shots"]))
    pick = "".join(f'<option value="{i}">{names[i]} ({sum(1 for r in rows if r["area"] == i)})</option>' for i in used)
    body = f"""<header class="head"><h1>Progress</h1><p class="lead">What was fixed, what is new and what looks better. Newest first, times are US Central.</p></header>
<div class="logbar" hidden><div class="chips" role="group" aria-label="Show"><div>{chips}</div></div><label>Area <select><option value="">All areas</option>{pick}</select></label><p class="dim" role="status"></p></div>
<div class="log">{out}</div><p class="empty" hidden>Nothing matches these filters. <button type="button" data-reset>Show everything</button></p>"""
    return shell("progress", "Progress", body, "Log of fixes, new features and pictures for INFALL.", stamp)


def page_then(data, names, stamp):
    out = []
    for i, name in names.items():
        states = [s for s in data["state"] if s["system"] == i and s.get("picture")]
        if len(states) < 2:
            continue
        last, before = states[-1], states[-2]
        sens = any(s.get("sensitive") for s in states)
        p = last["picture"]
        ratio = p["w"] / p["h"]
        sizes = "(min-width: 1500px) 1400px, 100vw"

        def side(s, cls):
            q = dict(s, sensitive=sens)
            return f'<div class="{cls}">{img(q, sizes)}</div>'

        def info(s):
            return (f'data-src="pics/{s["picture"]["name"]}-{s["picture"]["widths"][0]}.webp" data-big="{big(s)}" data-alt="{x(s["alt"])}" '
                    f'data-kind="{s["kind"]}" data-label="{KIND_SHORT[s["kind"]]}" data-title="{x(s["title"])}" data-text="{x(s["text"])}" data-when="{day(s["date"], False)}, {clock(s["time"])}"')
        strip = ""
        if len(states) > 2:
            strip = '<div class="strip" role="group" aria-label="Choose the older picture">' + "".join(
                f'<button type="button" aria-pressed="{"true" if s is before else "false"}" {info(s)}>'
                f'<span class="when">{day(s["date"], False)}, {clock(s["time"])}</span><span class="what">{x(s["title"])}</span></button>' for s in states[:-1]) + "</div>"
        out.append(f"""<section class="compare" id="{i}">
<h2>{name}</h2>
<div class="slider{' sensitive' if sens else ''}" style="--ratio:{ratio:.4f}">
{side(before, "a")}{side(last, "b")}
<span class="tag {before["kind"]} left">{KIND_SHORT[before["kind"]]}</span><span class="tag {last["kind"]} right">{KIND_SHORT[last["kind"]]}</span>
<input type="range" min="0" max="100" value="50" step="1" aria-label="{name}: share of the older picture">
<span class="grip" aria-hidden="true"></span>
{veil(big(last)) if sens else ""}</div>
<div class="pair"><div class="was"><p class="dim">Then, <span class="t-when">{day(before["date"], False)}, {clock(before["time"])}</span></p><h3>{x(before["title"])}</h3><p class="t-text">{x(before["text"])}</p></div>
<div class="is"><p class="dim">Now, {day(last["date"], False)}, {clock(last["time"])}</p><h3>{x(last["title"])}</h3><p>{x(last["text"])}</p></div></div>
{strip}</section>""")
    days = {}
    for m in data["milestone"]:
        days.setdefault(m["date"], []).append(m)
    line = ""
    for d in sorted(days, reverse=True):
        items = "".join(f'<li id="milestone-{m["id"]}"><time datetime="{m["date"]}T{m["time"]}">{clock(m["time"])}</time><div><h4>{x(m["title"])}</h4><p>{x(m["text"])}</p></div></li>' for m in reversed(days[d]))
        line += f"<h3>{day(d)}</h3><ol reversed>{items}</ol>"
    body = f"""<header class="head"><h1>Then and now</h1><p class="lead">Drag the slider to compare. Older is on the left, newer on the right.</p>
<p><a href="#timeline">Go to the timeline</a></p></header>
{"".join(out)}
<section class="timeline" id="timeline"><h2>Timeline</h2><p class="dim">Newest first. Times are US Central.</p>{line}</section>"""
    return shell("then", "Then and now", body, "Before and after comparisons and a development timeline for INFALL.", stamp)


def page_issues(data, names, stamp):
    issues = sorted(reversed(data["issue"]), key=lambda i: (i["state"] == "solved", PRIO.index(i["priority"])))
    cats = [c for c in dict.fromkeys(i["category"] for i in sorted(issues, key=lambda i: i["category"]))]

    def chips(field, values, label):
        b = f'<button type="button" data-f="{field}" data-v="" aria-pressed="true">All</button>'
        for v in values:
            count = sum(1 for i in issues if i[field] == v)
            b += f'<button type="button" data-f="{field}" data-v="{v}" aria-pressed="false">{STATE.get(v, v.capitalize())} <span class="count">{count}</span></button>'
        return f'<div class="chips" role="group" aria-label="{label}"><span>{label}</span><div>{b}</div></div>'
    rows = ""
    for i in issues:
        load = "".join(f"<i{' class=on' if k < 4 - PRIO.index(i['priority']) else ''}></i>" for k in range(4))
        how = f'<div><dt>Solved by</dt><dd>{x(i["how"])}</dd></div>' if i["state"] == "solved" else f'<div><dt>The plan</dt><dd>{x(i["plan"])}</dd></div>'
        date = f'Solved {day(i["solved"])}' if i["state"] == "solved" else f'Found {day(i["date"])}'
        pic = figure(i, "(min-width: 900px) 60vw, 100vw") if i.get("picture") else ""
        rows += f"""<li class="issue" id="{i["id"]}" data-category="{i["category"]}" data-priority="{i["priority"]}" data-state="{i["state"]}">
<div class="mark"><p class="prio"><span class="load" aria-hidden="true">{load}</span>{i["priority"].capitalize()}</p><p class="st s-{i["state"].replace(" ", "-")}">{STATE[i["state"]]}</p><p class="dim">{i["category"].capitalize()}<br>{date}</p></div>
<div class="body"><h2>{x(i["title"])}</h2><dl><div><dt>Problem</dt><dd>{x(i["wrong"])}</dd></div><div><dt>Where to see it</dt><dd>{x(i["seen"])}</dd></div>{how}</dl>{pic}</div></li>"""
    left = sum(1 for i in issues if i["state"] != "solved")
    body = f"""<header class="head"><h1>Issues</h1><p class="lead">Known problems in the current build. {left} open, {len(issues) - left} solved.</p></header>
<div class="filters" hidden>{chips("priority", PRIO, "Priority")}{chips("state", ["open", "in work", "solved"], "State")}{chips("category", cats, "Category")}<p class="dim" role="status" id="hits"></p></div>
<ol class="issues">{rows}</ol><p class="empty" hidden>No issues match these filters. <button type="button" data-reset>Show all issues</button></p>"""
    return shell("issues", "Issues", body, "Known issues in INFALL by priority, with a plan for each.", stamp)


COLUMNS = (("idea", "Ideas"), ("planned", "Planned"), ("in work", "In work"), ("testing", "Testing"), ("in the game", "In the game"))
ORDER = {1: "Now", 2: "Soon", 3: "Later"}
STEP = {"idea": "Idea", "planned": "Planned", "in work": "In work", "testing": "Testing", "in the game": "In the game"}


def page_roadmap(data, names, stamp):
    cards = data["card"]
    title = {c["id"]: c["title"] for c in cards}
    linked = {}
    for r in log_rows(data):
        if r["card"]:
            linked.setdefault(r["card"], []).append(r)
    late = lambda c: (c["date"], c["time"])

    def card(c):
        steps, done = c.get("steps", []), sum(1 for q in c.get("steps", []) if q.get("done"))
        pic = ""
        if c.get("picture"):
            p = c["picture"]
            src = f'pics/{p["name"]}-{"veil" if c.get("sensitive") else p["widths"][0]}.webp'
            pic = f'<span class="face"><img src="{src}" width="{p["w"]}" height="{p["h"]}" alt="" loading="lazy" decoding="async">{tag(c["kind"], True)}</span>'
        bar = f'<span class="done-bar"><i style="width:{100 * done / len(steps):.0f}%"></i></span><span class="dim">{done} of {len(steps)} steps done</span>' if steps else ""
        facts = " · ".join([names[c["system"]], *([f'build {c["build"]}'] if c.get("build") else []), *([ORDER[c["order"]].lower()] if c["state"] != "in the game" and c["order"] > 1 else [])])
        todo = "".join(f'<li class="{"done" if q.get("done") else "open"}">{x(q["text"])}<span class="far">{", done" if q.get("done") else ", not done"}</span></li>' for q in steps)
        needs = "".join(f'<li><a href="#card={i}">{x(title[i])}</a></li>' for i in c.get("needs", []))
        past = "".join(f'<li><time datetime="{h["date"]}T{h["time"]}">{day(h["date"], False)}, {clock(h["time"])}</time> <b>{STEP[h["to"]]}</b>{" " + x(h["text"]) if h.get("text") else ""}</li>' for h in reversed(c["history"]))
        news = "".join(f'<li><a href="progress.html#{r["id"]}">{x(r["title"])}</a> <span class="dim">{day(r["date"], False)}</span></li>' for r in linked.get(c["id"], []))
        full = (f'<p>{x(c["text"])}</p>' + (figure(c, "(min-width: 900px) 46rem, 100vw") if c.get("picture") else '<p class="nopic">No picture yet</p>')
                + (f'<p class="dim">{x(c["made"])}</p>' if c.get("made") else "") + (f'<h4>Steps</h4><ul class="steps">{todo}</ul>' if todo else "")
                + (f"<h4>Needs first</h4><ul>{needs}</ul>" if needs else "") + (f"<h4>On the Progress page</h4><ul>{news}</ul>" if news else "") + f'<h4>History</h4><ol class="past">{past}</ol>')
        words = " ".join([c["title"], c["text"], names[c["system"]], *(q["text"] for q in steps)]).lower()
        return f"""<li class="card" id="{c["id"]}" data-area="{c["system"]}" data-build="{c.get("build", "")}" data-order="{c["order"]}" data-words="{x(words)}">
<a class="open" href="#card={c["id"]}">{pic}<b class="name">{x(c["title"])}</b></a><p class="dim facts">{facts}</p>{bar}<p class="dim moved">Moved {day(c["date"], False)}, {clock(c["time"])}</p>
<details><summary>Details</summary><div class="full" data-title="{x(c["title"])}"><p class="st">{STEP[c["state"]]} <span class="dim">{facts}</span></p>{full}</div></details></li>"""
    out = tabs = ""
    for state, name in COLUMNS:
        mine = sorted((c for c in cards if c["state"] == state), key=late, reverse=True)
        if state != "in the game":
            mine.sort(key=lambda c: c["order"])
        key = state.replace(" ", "-")
        out += f'<section class="col" data-col="{key}"><h2>{name} <span class="count">{len(mine)}</span></h2><ul>{"".join(map(card, mine))}</ul></section>'
        tabs += f'<button type="button" data-tab="{key}" aria-pressed="false">{name} <span class="count">{len(mine)}</span></button>'
    opt = lambda f, rows: "".join(f'<option value="{v}">{t}</option>' for v, t in rows)
    areas = opt("area", ((i, n) for i, n in names.items() if any(c["system"] == i for c in cards)))
    builds = opt("build", ((b, f"Build {b}") for b in sorted({c["build"] for c in cards if c.get("build")}, key=lambda b: int(re.match(r"\d+", b)[0]), reverse=True)))
    changed, _, at = road_changed(data).partition("T")
    body = f"""<header class="head"><h1>Roadmap</h1><p class="lead">Everything planned for the game and where it stands. A card counts as in the game only when a build you can play has it.</p>
<p class="dim">Last change <time id="changed" datetime="{changed}T{at}">{day(changed, False)}, {clock(at)}</time> US Central. <span id="live" role="status"></span></p></header>
<div class="roadbar" hidden><label>Search <input type="search" autocomplete="off"></label><label>Area <select data-f="area"><option value="">All</option>{areas}</select></label>
<label>Build <select data-f="build"><option value="">All</option>{builds}</select></label><label>Order <select data-f="order"><option value="">All</option>{opt("order", ORDER.items())}</select></label>
<div class="chips"><div role="group" aria-label="View"><button type="button" data-view="" aria-pressed="true">Board</button><button type="button" data-view="list" aria-pressed="false">List</button></div></div></div>
<div class="tabs chips" hidden><div role="group" aria-label="Column">{tabs}</div></div>
<div id="board" data-version="{road_version(data)}">{out}</div><p class="empty" hidden>No card matches. <button type="button" data-reset>Show everything</button></p>
<p class="dim small">This page looks for changes every minute while it is open. GitHub needs {PAGES_DELAY} to put a change online.</p>"""
    return shell("roadmap", "Roadmap", body, "What is planned, in work, being tested and in the game for INFALL.", stamp)


CHANGED = None      # when the list last changed, set by write()
PAGES_DELAY = "about a minute"


def road_changed(data):
    return CHANGED or max(f'{c["date"]}T{c["time"]}' for c in data["card"])


def road_version(data):
    """Changes with everything that stands on the page, also with a new entry on the Progress page that belongs to a card."""
    news = [(r["id"], r["card"], r["title"]) for r in log_rows(data) if r["card"]]
    return hashlib.sha256(json.dumps([data["card"], news], sort_keys=True).encode()).hexdigest()[:12]


def page_next(data, names, stamp):
    body = """<header class="head"><h1>Roadmap</h1><p class="lead">The list of planned features is now the <a id="gone" href="roadmap.html">Roadmap</a>.</p></header>"""
    return shell("next", "Next", body, "Planned features for INFALL.", stamp).replace("</title>", '</title>\n<meta http-equiv="refresh" content="2; url=roadmap.html">', 1)


def f1(v):
    return f"{v:.1f}"


def bars(rows):
    m = max(ms for _, ms, _ in rows)
    return "".join(f'<li><span>{x(name)}</span><span class="track"><i{" class=rest" if rest else ""} style="width:{100 * ms / m:.1f}%"></i></span><b>{f1(ms)}</b></li>' for name, ms, rest in rows)


def table(ns, modes=False):
    ns = sorted(sorted(ns, key=lambda n: n.get("target", 0)), key=lambda n: (n["date"], n["time"]), reverse=True)
    rows = "".join(f'<tr><td>{day(n["date"])}, {clock(n["time"])}</td>{"<td>" + x(n.get("mode", "")) + "</td>" if modes else ""}<td class="n">{f1(n["ms"])}</td><td class="n">{1000 / n["ms"]:.0f}</td>'
                   f'<td>{n["size"]}{", inner size " + format(n["inner"], "g") + "%" if n.get("inner") else ""}</td><td>{x(n["text"])}</td></tr>' for n in ns)
    return (f'<h3>All measurements</h3><div class="scroll" tabindex="0" role="region" aria-label="Table of measurements"><table><thead><tr><th>When</th>{"<th>Mode</th>" if modes else ""}'
            f'<th class="n">ms</th><th class="n">fps</th><th>Size</th><th>What was measured</th></tr></thead><tbody>{rows}</tbody></table></div>')


def scene_modes(scene, ns):
    """A scene measured in several picture modes: the newest time of each mode, against the target of that mode."""
    last = sorted({n["mode"]: n for n in ns}.values(), key=lambda n: n["target"])
    over = [(n, n["ms"] - 1000 / n["target"]) for n in last]
    late = [f'{n["mode"]} is {f1(gap)} ms over its target.' for n, gap in over if gap > 0.2]   # 0.2 ms is the jitter of a measurement
    verdict = " ".join(late) or ("Each graphics mode hits its target." if len(last) > 1 else f'{last[0]["mode"]} mode hits its target.')
    return f"""<section class="scene"><h2>{x(scene)}</h2><p class="lead">{x(verdict)}</p>
<p class="axis">Milliseconds per frame, lower is better</p><ul class="parts">{bars([(f'{n["mode"]}, target {n["target"]} fps', n["ms"], False) for n in last])}</ul>
{table(ns, True)}</section>"""


def scene_line(scene, ns):
    last = ns[-1]
    top = max(40, max(n["ms"] for n in ns) * 1.15)
    pct = lambda ms: f"{100 * ms / top:.2f}%"
    at = lambda k: 50 if len(ns) == 1 else 8 + 84 * k / (len(ns) - 1)
    lines = "".join(f'<div class="target{" goal" if t == 25.0 else ""}" style="bottom:{pct(t)}"><span><b>{f1(t)} ms</b> {a}, {b}</span></div>' for t, a, b in TARGETS)
    path = " ".join(f"{'M' if k == 0 else 'L'}{at(k):.2f} {100 - 100 * n['ms'] / top:.2f}" for k, n in enumerate(ns))
    dots = "".join(f'<button type="button" class="dot{" last" if n is last else ""}" style="left:{at(k):.2f}%;bottom:{pct(n["ms"])}" aria-label="{f1(n["ms"])} milliseconds, {day(n["date"])}, {clock(n["time"])}"><span class="tip"><b>{f1(n["ms"])} ms</b><span>{day(n["date"], False)}, {clock(n["time"])}</span></span></button>' for k, n in enumerate(ns))
    gap = last["ms"] - 25.0
    verdict = f"{f1(gap)} ms over the 40 fps target." if gap > 0 else f"{f1(-gap)} ms under the 40 fps target."
    parts = ""
    split = next((n for n in reversed(ns) if n.get("parts")), None)
    if split:
        rest = round(split["ms"] - sum(p["ms"] for p in split["parts"]), 1)
        rows = [(p["name"], p["ms"], False) for p in sorted(split["parts"], key=lambda p: -p["ms"])] + ([("Everything else", rest, True)] if rest > 0 else [])
        parts = f'<h3>Where the {f1(split["ms"])} ms of {day(split["date"], False)}, {clock(split["time"])} go</h3><ul class="parts">{bars(rows)}</ul>'
    single = '<p class="dim">Only one measurement so far.</p>' if len(ns) == 1 else ""
    return f"""<section class="scene"><h2>{x(scene)}</h2><p class="lead">{f1(last["ms"])} ms per frame. {verdict}</p>
<div class="chart" role="group" aria-label="Milliseconds per frame, {x(scene)}. Lower is better"><p class="axis">Milliseconds per frame, lower is better</p><div class="plot">{lines}<div class="pts"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path d="{path}" vector-effect="non-scaling-stroke"/></svg>{dots}</div></div></div>
{single}{parts}
{table(ns)}</section>"""


def page_numbers(data, names, stamp):
    scenes = {}
    for n in data["number"]:
        scenes.setdefault(n["scene"], []).append(n)
    newest = sorted(scenes.items(), key=lambda s: (s[1][-1]["date"], s[1][-1]["time"]), reverse=True)
    out = "".join((scene_modes if ns[-1].get("mode") else scene_line)(scene, ns) for scene, ns in newest)
    body = f"""<header class="head"><h1>Numbers</h1><p class="lead">Frame times on a MacBook Pro with an M3 Max, the machine the game is developed on.</p></header>{out}"""
    return shell("numbers", "Numbers", body, "Measured frame times for INFALL.", stamp)


def page_gallery(data, names, stamp):
    rows = [(k, e) for k in ("state", "milestone", "issue", "card") for e in data[k]
            if e.get("gallery") not in (None, "", "off") and e.get("kind") == "engine" and e.get("picture")]
    featured = sorted((row for row in rows if row[1]["gallery"] != "auto"), key=lambda row: int(row[1]["gallery"].split()[0]))
    recent = sorted((row for row in rows if row[1]["gallery"] == "auto"),
                    key=lambda row: (row[1].get("gallery_at") or row[1]["date"] + "T" + row[1]["time"], row[1]["id"]), reverse=True)
    progress = {ident: f'progress.html#{r["id"]}' for r in log_rows(data)
                for ident in (r["id"], *r["twins"], *(q["id"] for q in r["shots"]))}
    locations = {**AREAS, **names}

    def piece(row, sizes):
        kind, entry = row
        ident = entry["id"]
        ranked = entry["gallery"] != "auto"
        title = entry["gallery"].split(" ", 1)[1] if ranked else entry["title"]
        place = entry.get("place") or locations.get(entry.get("system")) or entry.get("category", "INFALL").capitalize()
        fallback = {"state": f'index.html#{entry.get("system", "")}', "milestone": f'then.html#milestone-{ident}'}
        href = {"issue": f"issues.html#{ident}", "card": f"roadmap.html#card={ident}"}.get(kind) or progress.get(ident, fallback.get(kind))
        text = entry.get("gallery_text") or (entry.get("text") if ranked else "")
        note = f'<b>{x(title)}</b><span>{x(place)}</span> <a href="{href}">View entry</a>'
        if text:
            note += f'<p>{x(text)}</p>'
        return f'<li id="{ident}">{shot(dict(entry, video=None), sizes, note)}</li>'

    half = "(min-width: 900px) 50vw, 100vw"
    exhibit = '<ul class="wall featured">' + "".join(piece(row, "100vw" if i == 0 else half) for i, row in enumerate(featured)) + "</ul>" if featured else ""
    latest = '<h2 class="gallery-latest">Latest pictures</h2><ul class="wall">' + "".join(piece(row, half) for row in recent) + "</ul>" if recent else ""
    body = f"""<header class="head"><h1>Gallery</h1><p>Screenshots from INFALL. Open a picture to see it at full size.</p></header>
{exhibit}{latest}"""
    return shell("gallery", "Gallery", body, "Pictures from INFALL, a space game in the making.", stamp)


def page_credits(data, names, stamp):
    body = """<header class="head"><h1>Credits</h1></header>
<div class="credits">
<section><h2>Who makes this</h2><p>One person directs the project. Claude, an AI by Anthropic, does the planning, code and renders, and maintains this site, including the issue list.</p></section>
<section><h2>Engine</h2><p>Built with Unreal Engine. Work in progress. The portraits use MetaHuman, and the figure in the alley is Unreal's stock mannequin. INFALL is not affiliated with Epic Games.</p></section>
<section><h2>The old version</h2><p>Version 0.1 was made with <a href="https://godotengine.org">Godot</a>. The mock-ups are rendered in <a href="https://www.blender.org">Blender</a>.</p></section>
<section><h2>Music</h2><p>Music by Karl Casey @ White Bat Audio. Planned for radios, bars and clubs in the game.</p></section>
<section><h2>Inspiration</h2><p>Dead Space, No Man's Sky, Starfield and Cyberpunk 2077. INFALL is not affiliated with these games and uses nothing from them.</p></section>
<section><h2>Type</h2><p>Set in Archivo by Omnibus-Type, under the <a href="assets/fonts/OFL.txt">SIL Open Font License</a>.</p></section>
<section><h2>Rights</h2><p>All rights reserved unless a credit says otherwise.</p></section>
</div>"""
    return shell("credits", "Credits", body, "Credits for INFALL.", stamp)


def write(root, data, systems):
    f = root / "content" / "roadmap.json"
    global CHANGED
    CHANGED = json.loads(f.read_text())["changed"] if f.exists() else None
    names = {i: s["name"] for i, s in systems.items()}
    stamp = hashlib.sha256((root / "css/site.css").read_bytes() + (root / "js/site.js").read_bytes() + (root / "js/hero.js").read_bytes()).hexdigest()[:8]
    for name, make in (("index", page_now), ("gallery", page_gallery), ("progress", page_progress), ("then", page_then), ("issues", page_issues), ("roadmap", page_roadmap), ("next", page_next), ("numbers", page_numbers), ("credits", page_credits)):
        (root / f"{name}.html").write_text(make(data, names, stamp))
    (root / "roadmap.json").write_text(json.dumps({"version": road_version(data), "changed": road_changed(data), "cards": [
        {k: c[k] for k in ("id", "title", "text", "state", "system", "build", "order", "needs", "steps", "history", "date", "time") if k in c} for c in data["card"]]}, ensure_ascii=False) + "\n")
    (root / "content" / "manifest.json").write_text(json.dumps({"systems": list(systems.values()), **data}, indent=1, ensure_ascii=False) + "\n")
