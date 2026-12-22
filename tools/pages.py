"""Turns content/ into the pages. Called by showcase.py; nothing here is edited by hand after a change of content."""
import datetime, hashlib, html, json

KIND = {"engine": "In engine", "mockup": "Mock-up, not in the game", "goal": "Goal, not in the game", "old": "Old version in Godot"}
KIND_SHORT = {"engine": "In engine", "mockup": "Mock-up", "goal": "Goal", "old": "Old version"}
PAGES = [("index", "Now"), ("then", "Then and now"), ("issues", "Issues"), ("next", "Next"), ("numbers", "Numbers"), ("credits", "Credits")]
PRIO = ["critical", "high", "medium", "low"]
STATE = {"open": "Open", "in work": "In work", "solved": "Solved"}
TARGETS = [(33.3, "30 a second", "beauty mode"), (25.0, "40 a second", "the goal"), (16.7, "60 a second", "fast mode")]
x = html.escape


def day(s, year=True):
    d = datetime.date.fromisoformat(s)
    return f"{d.day} {d:%B}" + (f" {d.year}" if year else "")


def when(e):
    return f'<time datetime="{e["date"]}T{e["time"]}">{day(e["date"])}, {e["time"]}</time>'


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
    return (f'<div class="veil"><p>This picture shows wounds and blood.</p>'
            f'<button type="button" data-unveil>Show it</button><noscript><a href="{big}">Open the picture</a></noscript></div>')


def big(e):
    return f"pics/{e['picture']['name']}-{e['picture']['widths'][-1]}.webp"


def figure(e, sizes, eager=False):
    s = e.get("sensitive")
    inner = img(e, sizes, eager)
    inner = f'<div class="pic">{inner}{veil(big(e))}</div>' if s else f'<a class="pic" href="{big(e)}">{inner}</a>'
    p = e["picture"]
    limit = f' style="max-width:{int(p["w"] * 1.3)}px"' if p["w"] < 1400 else ""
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
<p class="dim">Unreal and Unreal Engine are trademarks or registered trademarks of Epic Games, Inc. in the United States of America and elsewhere. INFALL is an independent project. This site sets no cookies and counts nobody.</p>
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
    top = f"""<div class="hero">
<h1 aria-label="INFALL">{letters}</h1>
<div class="hook"><p class="lead">Thirty-one years ago your mother fell towards a black hole. She is still talking.</p>
<p>INFALL is a realistic and violent space game at the very beginning of its life. An AI, Claude, builds it and keeps this page, complaints about its own work included.</p></div>
</div>
"""
    legend = f"""<section class="legend" aria-label="How to read the labels">
<p>Every picture says how real it is. Of {len(pictures)} systems with a picture, {n["engine"]} are shown in the engine.</p>
<dl>
<div><dt>{tag("engine", True)}</dt><dd>Drawn by our build in Unreal Engine.</dd></div>
<div><dt>{tag("mockup", True)}</dt><dd>A render from Blender. It shows a plan, not the game.</dd></div>
<div><dt>{tag("goal", True)}</dt><dd>Where it should go.</dd></div>
<div><dt>{tag("old", True)}</dt><dd>Version 0.1, made in Godot the night before. Nobody works on it any more.</dd></div>
</dl>
</section>"""

    def block(i, s, first=False):
        more = f'<p class="more"><a href="then.html#{i}">How it looked before</a></p>' if sum(1 for q in by[i] if q.get("picture")) > 1 else ""
        sizes = "100vw" if first else "(min-width: 1000px) 66vw, 100vw"
        return f"""<article class="now{' first' if first else ''}" id="{i}">
{figure(s, sizes, first)}
<div class="words"><p class="system">{names[i]}</p><h2>{x(s["title"])}</h2><p>{x(s["text"])}</p><p class="dim">{when(s)}</p>{more}</div>
</article>"""
    none = "".join(f'<li id="{i}"><p class="system">{names[i]}</p><h3>{x(s["title"])}</h3><p>{x(s["text"])}</p><p class="nopic">No picture yet</p></li>' for i, s in without)
    body = block(hi, hero, True) + legend + "".join(block(i, s) for i, s in rest)
    if none:
        body += f'<section class="without"><h2>Systems without a picture</h2><ul>{none}</ul></section>'
    body += f'<p class="onward"><a href="issues.html">{openi} things are wrong with all this. Here they are</a></p>'
    return shell("index", "Now", body, "What exists of INFALL today, in pictures that say how real they are.", stamp, top)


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
                    f'data-kind="{s["kind"]}" data-label="{KIND_SHORT[s["kind"]]}" data-title="{x(s["title"])}" data-text="{x(s["text"])}" data-when="{day(s["date"], False)}, {s["time"]}"')
        strip = ""
        if len(states) > 2:
            strip = '<div class="strip" role="group" aria-label="Choose the older picture">' + "".join(
                f'<button type="button" aria-pressed="{"true" if s is before else "false"}" {info(s)}>'
                f'<span class="when">{day(s["date"], False)}, {s["time"]}</span><span class="what">{x(s["title"])}</span></button>' for s in states[:-1]) + "</div>"
        out.append(f"""<section class="compare" id="{i}">
<h2>{name}</h2>
<div class="slider{' sensitive' if sens else ''}" style="--ratio:{ratio:.4f}">
{side(before, "a")}{side(last, "b")}
<span class="tag {before["kind"]} left">{KIND_SHORT[before["kind"]]}</span><span class="tag {last["kind"]} right">{KIND_SHORT[last["kind"]]}</span>
<input type="range" min="0" max="100" value="50" step="1" aria-label="{name}: share of the older picture">
<span class="grip" aria-hidden="true"></span>
{veil(big(last)) if sens else ""}</div>
<div class="pair"><div class="was"><p class="dim">Then, <span class="t-when">{day(before["date"], False)}, {before["time"]}</span></p><h3>{x(before["title"])}</h3><p class="t-text">{x(before["text"])}</p></div>
<div class="is"><p class="dim">Now, {day(last["date"], False)}, {last["time"]}</p><h3>{x(last["title"])}</h3><p>{x(last["text"])}</p></div></div>
{strip}</section>""")
    days = {}
    for m in data["milestone"]:
        days.setdefault(m["date"], []).append(m)
    line = ""
    for d in sorted(days, reverse=True):
        items = "".join(f'<li><time datetime="{m["date"]}T{m["time"]}">{m["time"]}</time><div><h4>{x(m["title"])}</h4><p>{x(m["text"])}</p></div></li>' for m in reversed(days[d]))
        line += f"<h3>{day(d)}</h3><ol reversed>{items}</ol>"
    body = f"""<header class="head"><h1>Then and now</h1><p class="lead">Drag the line. Left is older, right is newer. With the keyboard, use the arrow keys.</p>
<p><a href="#timeline">Go to the timeline</a></p></header>
{"".join(out)}
<section class="timeline" id="timeline"><h2>Timeline</h2><p class="dim">Newest first. Times are US Central.</p>{line}</section>"""
    return shell("then", "Then and now", body, "Before and after for each system of INFALL, and a timeline.", stamp)


def page_issues(data, names, stamp):
    issues = sorted(reversed(data["issue"]), key=lambda i: (i["state"] == "solved", PRIO.index(i["priority"])))
    cats = [c for c in dict.fromkeys(i["category"] for i in sorted(issues, key=lambda i: i["category"]))]

    def chips(field, values, label):
        b = f'<button type="button" data-f="{field}" data-v="" aria-pressed="true">All</button>'
        for v in values:
            count = sum(1 for i in issues if i[field] == v)
            b += f'<button type="button" data-f="{field}" data-v="{v}" aria-pressed="false">{v.capitalize()} <span class="count">{count}</span></button>'
        return f'<div class="chips" role="group" aria-label="{label}"><span>{label}</span><div>{b}</div></div>'
    rows = ""
    for i in issues:
        load = "".join(f"<i{' class=on' if k < 4 - PRIO.index(i['priority']) else ''}></i>" for k in range(4))
        how = f'<div><dt>Solved by</dt><dd>{x(i["how"])}</dd></div>' if i["state"] == "solved" else f'<div><dt>The plan</dt><dd>{x(i["plan"])}</dd></div>'
        date = f'Solved {day(i["solved"])}' if i["state"] == "solved" else f'Found {day(i["date"])}'
        pic = figure(i, "(min-width: 900px) 60vw, 100vw") if i.get("picture") else ""
        rows += f"""<li class="issue" id="{i["id"]}" data-category="{i["category"]}" data-priority="{i["priority"]}" data-state="{i["state"]}">
<div class="mark"><p class="prio"><span class="load" aria-hidden="true">{load}</span>{i["priority"].capitalize()}</p><p class="st s-{i["state"].replace(" ", "-")}">{STATE[i["state"]]}</p><p class="dim">{i["category"].capitalize()}<br>{date}</p></div>
<div class="body"><h2>{x(i["title"])}</h2><dl><div><dt>What is wrong</dt><dd>{x(i["wrong"])}</dd></div><div><dt>How one sees it</dt><dd>{x(i["seen"])}</dd></div>{how}</dl>{pic}</div></li>"""
    left = sum(1 for i in issues if i["state"] != "solved")
    body = f"""<header class="head"><h1>Issues</h1><p class="lead">What the builder itself finds wrong with the current build. {left} open or in work, {len(issues) - left} solved.</p></header>
<div class="filters" hidden>{chips("priority", PRIO, "Priority")}{chips("state", ["open", "in work", "solved"], "State")}{chips("category", cats, "Category")}<p class="dim" role="status" id="hits"></p></div>
<ol class="issues">{rows}</ol><p class="empty" hidden>Nothing fits this choice. <button type="button" data-reset>Show all issues</button></p>"""
    return shell("issues", "Issues", body, "What is wrong with INFALL, by priority, with a plan for each.", stamp)


def page_next(data, names, stamp):
    order = {"in work": 0, "planned": 1, "idea": 2, "done": 3}
    goals = sorted(data["goal"], key=lambda g: (bool(g.get("sensitive")), order[g["state"]]))
    word = {"in work": "In work", "planned": "Planned", "idea": "Idea", "done": "Done"}

    def text(g, h):
        made = f'<p class="dim">{x(g["made"])}</p>' if g.get("made") else ""
        return f'<p class="st g-{g["state"].replace(" ", "-")}">{word[g["state"]]}</p><{h}>{x(g["title"])}</{h}><p>{x(g["text"])}</p>{made}'
    pics = "".join(f'<article class="goal" id="{g["id"]}">{figure(g, "(min-width: 900px) 48vw, 100vw")}<div class="words">{text(g, "h2")}</div></article>' for g in goals if g.get("picture"))
    bare = "".join(f'<li id="{g["id"]}">{text(g, "h3")}<p class="nopic">No picture yet</p></li>' for g in goals if not g.get("picture"))
    body = f"""<header class="head"><h1>Next</h1><p class="lead">What the game is meant to become. None of these pictures is the game: they are goals, and some come from the old version, which had the idea first and the looks last.</p></header>
<div class="goals">{pics}</div>
<section class="without"><h2>Written down, no picture yet</h2><ul>{bare}</ul></section>"""
    return shell("next", "Next", body, "The backlog of INFALL: features and systems, with goal pictures where we have our own.", stamp)


def f1(v):
    return f"{v:.1f}"


def page_numbers(data, names, stamp):
    scenes = {}
    for n in data["number"]:
        scenes.setdefault(n["scene"], []).append(n)
    out = ""
    for scene, ns in scenes.items():
        last = ns[-1]
        top = max(40, max(n["ms"] for n in ns) * 1.15)
        pct = lambda ms: f"{100 * ms / top:.2f}%"
        at = lambda k: 50 if len(ns) == 1 else 8 + 84 * k / (len(ns) - 1)
        lines = "".join(f'<div class="target{" goal" if t == 25.0 else ""}" style="bottom:{pct(t)}"><span><b>{f1(t)} ms</b> {a}, {b}</span></div>' for t, a, b in TARGETS)
        path = " ".join(f"{'M' if k == 0 else 'L'}{at(k):.2f} {100 - 100 * n['ms'] / top:.2f}" for k, n in enumerate(ns))
        dots = "".join(f'<button type="button" class="dot{" last" if n is last else ""}" style="left:{at(k):.2f}%;bottom:{pct(n["ms"])}" aria-label="{f1(n["ms"])} milliseconds, {day(n["date"])}, {n["time"]}"><span class="tip"><b>{f1(n["ms"])} ms</b><span>{day(n["date"], False)}, {n["time"]}</span></span></button>' for k, n in enumerate(ns))
        gap = last["ms"] - 25.0
        verdict = f"{f1(gap)} ms too slow for the goal of 40 pictures a second." if gap > 0 else f"{f1(-gap)} ms to spare at 40 pictures a second."
        parts = ""
        split = next((n for n in reversed(ns) if n.get("parts")), None)
        if split:
            rest = round(split["ms"] - sum(p["ms"] for p in split["parts"]), 1)
            ps = sorted(split["parts"], key=lambda p: -p["ms"]) + ([{"name": "Everything else, by subtraction", "ms": rest, "rest": 1}] if rest > 0 else [])
            m = max(p["ms"] for p in ps)
            parts = f'<h3>Where the {f1(split["ms"])} ms of {day(split["date"], False)}, {split["time"]} go</h3><ul class="parts">' + "".join(
                f'<li><span>{x(p["name"])}</span><span class="track"><i{" class=rest" if p.get("rest") else ""} style="width:{100 * p["ms"] / m:.1f}%"></i></span><b>{f1(p["ms"])}</b></li>' for p in ps) + "</ul>"
        rows = "".join(f'<tr><td>{day(n["date"])}, {n["time"]}</td><td class="n">{f1(n["ms"])}</td><td class="n">{1000 / n["ms"]:.0f}</td><td>{n["size"]}{", inner size " + format(n["inner"], "g") + " %" if n.get("inner") else ""}</td><td>{x(n["text"])}</td></tr>' for n in reversed(ns))
        single = '<p class="dim">One measurement is a point, not a trend. The line starts with the second one.</p>' if len(ns) == 1 else ""
        out += f"""<section class="scene"><h2>{x(scene)}</h2><p class="lead">{f1(last["ms"])} ms for one picture. {verdict}</p>
<div class="chart" role="group" aria-label="Milliseconds for one picture, {x(scene)}. Lower is better"><p class="axis">Milliseconds for one picture, lower is better</p><div class="plot">{lines}<div class="pts"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path d="{path}" vector-effect="non-scaling-stroke"/></svg>{dots}</div></div></div>
{single}{parts}
<h3>All measurements</h3><div class="scroll" tabindex="0" role="region" aria-label="Table of measurements"><table><thead><tr><th>When</th><th class="n">ms</th><th class="n">Pictures a second</th><th>Size</th><th>What was measured</th></tr></thead><tbody>{rows}</tbody></table></div></section>"""
    body = f"""<header class="head"><h1>Numbers</h1><p class="lead">How long one picture takes on the machine the game is built on, a MacBook Pro with an M3 Max.</p></header>{out}"""
    return shell("numbers", "Numbers", body, "Measured frame times of INFALL against the targets.", stamp)


def page_credits(data, names, stamp):
    body = """<header class="head"><h1>Credits</h1></header>
<div class="credits">
<section><h2>Who makes this</h2><p>One person with wishes and a very precise eye, and Claude, an AI by Anthropic, which plans, writes the code, builds the pictures and maintains this site. The list of issues is Claude's own opinion of Claude's work.</p></section>
<section><h2>Engine</h2><p>Built with Unreal Engine. Work in progress. The portraits use MetaHuman, the figure in the street is the engine's stock mannequin and stands in for people who do not exist yet. INFALL has no connection with Epic Games beyond using its engine.</p></section>
<section><h2>The old version</h2><p>Version 0.1 was made with <a href="https://godotengine.org">Godot</a>. The mock-ups are rendered in <a href="https://www.blender.org">Blender</a>.</p></section>
<section><h2>Music</h2><p>Music by Karl Casey @ White Bat Audio. It is planned for radios, bars and clubs inside the game. There is no sound on this site.</p></section>
<section><h2>Inspiration</h2><p>Dead Space for the dread, No Man's Sky for the freedom, Starfield for ships one lives in, Cyberpunk 2077 for the city. Their makers have nothing to do with INFALL, and nothing here is taken from their games.</p></section>
<section><h2>Type</h2><p>Set in Archivo by Omnibus-Type, under the <a href="assets/fonts/OFL.txt">SIL Open Font License</a>.</p></section>
<section><h2>Rights</h2><p>The pictures and texts are work in progress. All rights reserved unless a credit says otherwise.</p></section>
</div>"""
    return shell("credits", "Credits", body, "Who and what INFALL is made with.", stamp)


def write(root, data, systems):
    names = {i: s["name"] for i, s in systems.items()}
    stamp = hashlib.sha256((root / "css/site.css").read_bytes() + (root / "js/site.js").read_bytes()).hexdigest()[:8]
    for name, make in (("index", page_now), ("then", page_then), ("issues", page_issues), ("next", page_next), ("numbers", page_numbers), ("credits", page_credits)):
        (root / f"{name}.html").write_text(make(data, names, stamp))
    (root / "content" / "manifest.json").write_text(json.dumps({"systems": list(systems.values()), **data}, indent=1, ensure_ascii=False) + "\n")
