"""The showcase tool: checks an entry, makes the web pictures, rebuilds the pages, publishes. Standard library only.

Every change is made in a throwaway worktree on top of the newest published state. The clone itself and the site
change only after everything has passed, so a mistake leaves nothing behind."""
import argparse, datetime, importlib.util, json, os, pathlib, re, signal, subprocess, sys, tempfile, time, zoneinfo

CLONE = pathlib.Path(__file__).resolve().parent.parent
LOCK = CLONE / ".git" / "showcase.lock"
PRIVATE = CLONE / ".git" / "info" / "showcase-private.txt"   # words that may not appear. Never published, on purpose.
KINDS = ("engine", "mockup", "goal", "old")
CATEGORIES = ("graphics", "performance", "physics", "movement", "combat and controls", "people and animation", "gore",
              "stellar bodies and awe", "atmosphere", "ships", "sound", "story", "tools")
PRIORITIES = ("critical", "high", "medium", "low")
ISSUE_STATES = ("open", "in work", "solved")
CARD_STATES = ("idea", "planned", "in work", "testing", "in the game")
FOLDERS = {"state": "states", "issue": "issues", "card": "cards", "number": "numbers", "milestone": "milestones"}
MARKS = ("new", "fixed", "better", "work", "none")
WHERES = ("game", "test", "unseen", "render", "trailer", "old")
EXTRA_AREAS = ("graphics", "performance", "tools")    # areas of the Progress page that are no systems
LOG = {"mark", "where", "build", "shows", "before"}   # how an entry stands on the Progress page
FIELDS = {  # needed, allowed besides
    "state": ({"system", "title", "text", "date", "time"}, {"kind", "picture", "alt", "sensitive", "front", "video"} | LOG),
    "issue": ({"category", "priority", "title", "wrong", "seen", "plan", "state", "date", "time"}, {"solved", "solved_time", "how", "picture", "alt", "kind", "sensitive", "system", "after"} | LOG),
    # comes from the list of the project (tools/road.sh there), never by hand. Nothing else of a card may be public.
    "card": ({"title", "text", "state", "system", "order", "date", "time", "history"}, {"build", "needs", "steps", "kind", "picture", "alt", "made", "sensitive", "video", "look", "shown", "shown_time", "mark"}),
    "number": ({"scene", "ms", "size", "text", "date", "time"}, {"inner", "parts", "mode", "target"}),
    "milestone": ({"title", "text", "date", "time", "mark"}, {"system", "kind", "picture", "alt", "sensitive", "video", "release"} | LOG),
}
for _k in ("state", "issue", "milestone", "card"):
    FIELDS[_k][1].update(("gallery", "gallery_text", "gallery_at", "place"))
for _k in ("state", "issue", "milestone"):
    FIELDS[_k][1].add("card")      # id of the card on the Roadmap page it belongs to


class Stop(Exception):
    pass


def run(*cmd, cwd=None, ok=False):
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True)
    if r.returncode and not ok:
        raise Stop(f"`{' '.join(str(c) for c in cmd[:4])}` failed: {(r.stderr or r.stdout).strip()[-400:]}")
    return r


def git(*a, cwd=CLONE, ok=False):
    """git with a time limit: 120 s for what talks to GitHub, 30 s for the rest, one repeat at most."""
    limit = 120 if a[0] in ("push", "fetch", "pull") else 30
    cmd = ["git", *map(str, a)]
    for attempt in (1, 2):
        # its own process group, so that a helper git started (ssh, https) is stopped with it
        p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
        try:
            out, err = p.communicate(timeout=limit)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            try:
                p.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                pass
            print(f"`git {a[0]}` gave no answer in {limit} s (try {attempt} of 2).", file=sys.stderr)
            continue
        if p.returncode and not ok:
            raise Stop(f"`{' '.join(cmd[:4])}` failed: {(err or out).strip()[-400:]}")
        return subprocess.CompletedProcess(cmd, p.returncode, out, err)
    raise Stop(f"`git {a[0]}` gave no answer twice. Look at the site before you try again: the change may or may not be online.")


def now():
    return datetime.datetime.now(zoneinfo.ZoneInfo("America/Chicago"))


# ---------------------------------------------------------------- what may not be published
SECRETS = [
    (r"/Users/|/home/\w|/private/|/Volumes/|/var/folders|(?<![\w.])~/", "a private file path"),
    (r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}", "an email address"),
    (r"\b(?:10|127)\.\d+\.\d+\.\d+\b|\b192\.168\.\d+\.\d+\b|\b172\.(?:1[6-9]|2\d|3[01])\.\d+\.\d+\b|\b100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.\d+\b|\b[\w-]+\.(?:local|ts\.net)\b", "a home network address"),
    (r"\bsk-[\w-]{16,}|\bgh[oprsu]_\w{20,}|\bgithub_pat_\w+|\bAKIA\w{12,}|\bxox[abp]-|-----BEGIN|\beyJ[\w-]{20,}\.|\bhf_\w{20,}|\bAIza[\w-]{30,}", "a key or token"),
    (r"(?i)\b(?:password|passwd|secret|api[_ ]?key|token)\s*[:=]\s*\S+", "a password or key"),
    (r"\b[0-9a-f]{40,}\b", "a long key-like number"),
]
_words = _quotes = None


def private_words():
    """Names from this Mac and the private list, one per line. `spoiler: x` lines are plot."""
    global _words
    if _words is None:
        _words = []
        full = run("id", "-F", ok=True).stdout.split()
        for w in full[1:] + [run("scutil", "--get", "LocalHostName", ok=True).stdout.strip()]:
            if len(w) > 3:
                _words.append((re.compile(r"(?i)(?<!\w)" + re.escape(w) + r"(?!\w)"), "a personal name"))
        if full and len(full[0]) > 2:   # may be an ordinary word too: only with a capital letter
            _words.append((re.compile(r"(?<!\w)" + re.escape(full[0].capitalize()) + r"(?!\w)"), "a personal name"))
        if PRIVATE.exists():
            for line in PRIVATE.read_text().splitlines():
                line = line.strip()
                if not line or line[0] == "#":
                    continue
                what = "something private"
                if line.startswith("spoiler:"):
                    what, line = "a part of the plot (no spoilers)", line[8:].strip()
                _words.append((re.compile(r"(?i)(?<!\w)" + re.escape(line) + r"(?!\w)"), what))
        else:
            print("Note: this clone has no list of private words, so spoilers and project names are not caught.", file=sys.stderr)
    return _words


def shingles(text, n=7):
    w = re.findall(r"[a-z0-9']+", text.lower().replace("\u2019", "'"))
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def quoted():
    """Seven words in a row out of something that stands in quotes in the design papers: a message or a line of the story."""
    global _quotes
    if _quotes is None:
        _quotes = set()
        for f in (CLONE.parent / "infall-ue" / "docs").glob("*.md"):
            for q in re.findall(r"[\"\u201c]([^\"\u201d\n]{30,})[\"\u201d]", f.read_text(errors="ignore")):
                _quotes |= shingles(q)
    return _quotes


def refuse_private(text, where):
    for pattern, what in SECRETS:
        m = re.search(pattern, text)
        if m:
            raise Stop(f"{where} contains {what} (starts with \"{m.group(0)[:6]}\"). Take it out and try again.")
    for pattern, what in private_words():
        m = pattern.search(text)
        if m:
            raise Stop(f"{where} contains {what}: \"{m.group(0)}\". Take it out and try again.")


# ---------------------------------------------------------------- checks
def systems(root):
    return {s["id"]: s for s in json.loads((root / "content" / "systems.json").read_text())}


def check_entry(root, kind, e, where=None):
    where = where or f"This {kind}"
    need, more = FIELDS[kind]
    missing = sorted(k for k in need if e.get(k) in (None, ""))
    if missing:
        raise Stop(f"{where} lacks: {', '.join(missing)}.")
    extra = sorted(set(e) - need - more - {"id"})
    if extra:
        raise Stop(f"{where} has unknown fields: {', '.join(extra)}. Allowed: {', '.join(sorted(need | more))}.")

    def one_of(field, allowed):
        if e.get(field) is not None and e[field] not in allowed:
            raise Stop(f"{where}: {field} is \"{e[field]}\", but it has to be one of: {', '.join(allowed)}.")
    one_of("kind", KINDS)
    one_of("system", (*systems(root), *(EXTRA_AREAS if kind in ("issue", "milestone") else ())))
    one_of("mark", MARKS), one_of("where", WHERES)
    if kind == "milestone" and e["mark"] != "none" and not e.get("system"):
        raise Stop(f"{where} stands on the Progress page, so it needs --system: {', '.join((*systems(root), *EXTRA_AREAS))}. Plans and orders take --mark none.")
    if e.get("mark") == "work" and not (e.get("picture") or e.get("shows") or re.search(r"\d", e.get("text", ""))):
        raise Stop(f"{where} is marked as in work. That needs a picture or a measured number in the text; plans belong on the roadmap.")
    if e.get("build") and not re.fullmatch(r"\d{1,3}[a-z]?", str(e["build"])):
        raise Stop(f"{where}: build is \"{e['build']}\", but it has to look like 7.")
    if e.get("build") and e.get("where") not in (None, "game"):
        raise Stop(f"{where} names a build, so it is in the game. Leave --where out, or leave --build out.")
    if "shows" in e and not (isinstance(e["shows"], list) and all(isinstance(i, str) for i in e["shows"])):
        raise Stop(f"{where}: shows has to be a list of ids.")
    if kind == "issue":
        one_of("category", CATEGORIES), one_of("priority", PRIORITIES), one_of("state", ISSUE_STATES)
        if e["state"] == "solved" and not (e.get("solved") and e.get("how")):
            raise Stop(f"{where} is solved, so it needs the date (solved) and how it was solved (how).")
    if kind == "card":
        check_card(e, where)
    for f in ("date", "solved", "shown"):
        if e.get(f):
            try:
                day = datetime.date.fromisoformat(e[f])
            except (ValueError, TypeError):
                raise Stop(f"{where}: {f} is \"{e[f]}\", but it has to look like 2026-12-22.")
            if day > now().date():
                raise Stop(f"{where}: {f} {e[f]} lies in the future.")
    for f in ("time", "solved_time", "shown_time"):
        if f in e and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", e[f]):
            raise Stop(f"{where}: {f} is \"{e[f]}\", but it has to look like 14:05 (US Central).")
    if kind == "number":
        if not isinstance(e["ms"], (int, float)) or not 0 < e["ms"] < 2000:
            raise Stop(f"{where}: ms has to be a number of milliseconds for one picture, for example 31.0.")
        if not re.fullmatch(r"\d{3,5}x\d{3,5}", e["size"]):
            raise Stop(f"{where}: size has to look like 3456x2234.")
        if e.get("target") not in (None, 30, 40, 60):
            raise Stop(f"{where}: target is the frame rate it should reach: 30, 40 or 60.")
        if bool(e.get("mode")) != bool(e.get("target")):
            raise Stop(f"{where}: mode (\"Beauty\") and target (30) belong together.")
        if len(e.get("mode") or "") > 24:
            raise Stop(f"{where}: the mode has {len(e['mode'])} characters, at most 24 fit.")
        if sum(p["ms"] for p in e.get("parts", [])) > e["ms"] + 0.05:
            raise Stop(f"{where}: the parts add up to more than the whole picture.")
    if len(e.get("title", "")) > 90:
        raise Stop(f"{where}: the title has {len(e['title'])} characters, at most 90 fit.")
    for f, v in e.items():
        if isinstance(v, str) and len(v) > 900:
            raise Stop(f"{where}: {f} has {len(v)} characters, at most 900 fit.")
    if e.get("picture"):
        if not e.get("alt"):
            raise Stop(f"{where} has a picture, so it needs --alt: what one really sees in it.")
        if not e.get("kind"):
            raise Stop(f"{where} has a picture, so it needs --kind: {', '.join(KINDS)}.")
    elif e.get("kind"):
        raise Stop(f"{where} has a kind but no picture. Leave --kind out: the page then says \"No picture yet\".")
    gallery = e.get("gallery")
    if gallery and gallery != "off" and (not isinstance(gallery, str) or not e.get("picture") or e.get("kind") != "engine" or
                                         (gallery != "auto" and not re.fullmatch(r"\d{1,2} \S.{0,59}", gallery))):
        raise Stop(f'{where}: gallery is auto, off, or a rank and title such as "2 The cut", for an engine picture.')
    if "gallery_at" in e and (not isinstance(e["gallery_at"], str) or
                              not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{6}", e["gallery_at"])):
        raise Stop(f"{where}: gallery_at must be a local timestamp with microseconds.")
    if e.get("place") and (not isinstance(e["place"], str) or len(e["place"]) > 90):
        raise Stop(f"{where}: place needs to be a short location name.")
    if e.get("video") and (not e.get("picture") or e.get("sensitive")):
        raise Stop(f"{where} has a video, so it needs --picture as its still frame, and it cannot be sensitive.")
    refuse_private(json.dumps({k: v for k, v in e.items() if k not in ("picture", "video")}, ensure_ascii=False), where)
    hit = [s for f in ("title", "text", "wrong", "seen", "plan", "how", "alt") for s in shingles(e.get(f, "")) if s in quoted()]
    if hit:
        raise Stop(f"{where} repeats quoted words from the design papers (\"{hit[0]}\"). Say it in other words.")


def check_card(e, where):
    if e["state"] not in CARD_STATES:
        raise Stop(f"{where}: state is \"{e['state']}\", but it has to be one of: {', '.join(CARD_STATES)}.")
    if e["order"] not in (1, 2, 3):
        raise Stop(f"{where}: order has to be 1 (now), 2 (soon) or 3 (later).")
    if e["state"] == "in the game" and not e.get("build"):
        raise Stop(f"{where} is in the game, so it needs the build that has it.")
    for name, allowed in (("steps", {"text", "done"}), ("history", {"date", "time", "to", "text"})):
        for row in e.get(name, []):
            if not isinstance(row, dict) or set(row) - allowed:
                raise Stop(f"{where}: {name} has a field that is not public. Allowed: {', '.join(sorted(allowed))}.")
    lines = [r["text"] for n in ("steps", "history") for r in e.get(n, []) if r.get("text")]
    if any(len(t) > 300 for t in lines):
        raise Stop(f"{where}: a step or a line of the history is longer than 300 characters.")
    hit = [q for t in lines for q in shingles(t) if q in quoted()]
    if hit:
        raise Stop(f"{where} repeats quoted words from the design papers (\"{hit[0]}\"). Say it in other words.")


def put_cards(root, cards):
    """The whole public list replaces the old one. `picture` and `video` are files on this Mac, or "keep" for what the site has already."""
    folder = root / "content" / "cards"
    folder.mkdir(parents=True, exist_ok=True)
    old = {f.stem: json.loads(f.read_text()) for f in folder.glob("*.json")}
    ids = {c.get("id") for c in cards}
    if len(ids) != len(cards):
        raise Stop("Two cards have the same id.")
    if old and len(cards) < len(old) * 0.7:
        raise Stop(f"The list has {len(cards)} cards and the site {len(old)}. That looks like a mistake; nothing was changed.")
    t, loud = now(), []
    for c in cards:
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,79}", c.get("id", "")):
            raise Stop(f"The id \"{c.get('id')}\" may only have a-z, 0-9 and hyphens.")
        was = old.get(c["id"], {})
        small = c.pop("small", False)
        if c.pop("no_gallery", False):
            c["gallery"] = "off"
        for field in ("gallery", "gallery_at", "gallery_text", "place"):
            if field in was:
                c.setdefault(field, was[field])
        for i in c.get("needs", []):
            if i not in ids:
                raise Stop(f"The card \"{c['id']}\" needs \"{i}\", but there is no such public card.")
        same = c.get("look") and c.get("look") == was.get("look")
        for f in ("picture", "video"):
            if c.get(f) and (c[f] == "keep" or same):
                if not was.get(f):
                    raise Stop(f"The card \"{c['id']}\" keeps a {f}, but the site has none.")
                c[f] = was[f]
        if isinstance(c.get("picture"), str):
            set_gallery(c, t)
            c["picture"] = make_picture(root, c["picture"], c["id"], sensitive=c.get("sensitive"),
                                        engine=c.get("kind") == "engine", small=small)
            c["shown"], c["shown_time"] = t.date().isoformat(), t.strftime("%H:%M")
            loud.append(c["id"])
        elif c.get("picture") and was.get("shown"):
            c["shown"], c["shown_time"] = was["shown"], was["shown_time"]
        if not c.get("picture") or c.get("kind") != "engine":
            if c.get("gallery") != "off":
                c.pop("gallery", None)
        if c.get("gallery") != "auto":
            c.pop("gallery_at", None)
        check_entry(root, "card", c, f"The card \"{c['id']}\"")
        if isinstance(c.get("video"), str):
            c["video"] = make_video(root, c["video"], c["id"])
        (folder / f"{c['id']}.json").write_text(json.dumps(c, indent=2, ensure_ascii=False) + "\n")
    for i in set(old) - ids:
        (folder / f"{i}.json").unlink()
    let_go(root, set(old) - ids)
    keep = {f"{e[k]['name']}" for v in load(root).values() for e in v for k in ("picture", "video") if e.get(k)}
    for i, e in old.items():
        now_has = json.loads((folder / f"{i}.json").read_text()) if i in ids else {}
        if e.get("picture") and not now_has.get("picture") and e["picture"]["name"] not in keep:
            for f in (root / "pics").glob(f"{e['picture']['name']}-*.webp"):
                if re.fullmatch(re.escape(e["picture"]["name"]) + r"-(\d+|veil)\.webp", f.name):
                    f.unlink()
        if e.get("video") and not now_has.get("video") and e["video"]["name"] not in keep:
            (root / "clips" / f"{e['video']['name']}.mp4").unlink(missing_ok=True)
    new = {f.stem: json.loads(f.read_text()) for f in folder.glob("*.json")}
    if new != old:
        (root / "content" / "roadmap.json").write_text(json.dumps({"changed": t.strftime("%Y-%m-%dT%H:%M")}) + "\n")
    return loud


def let_go(root, gone):
    """Cards that were taken back: other entries stop pointing to them. Their own words stay, so it says which ones they are."""
    for f in sorted((root / "content").glob("*/*.json")) if gone else []:
        e = json.loads(f.read_text())
        hit = {e.get("card"), e.get("before"), *e.get("shows", []), *(e.get("needs", []) if f.parent.name == "cards" else [])} & gone
        if not hit:
            continue
        for k in ("card", "before"):
            if e.get(k) in gone:
                del e[k]
        for k in ("shows", "needs"):
            if k in e:
                e[k] = [i for i in e[k] if i not in gone]
                if not e[k]:
                    del e[k]
        f.write_text(json.dumps(e, indent=2, ensure_ascii=False) + "\n")
        print(f"Note: \"{e['id']}\" was tied to {', '.join(sorted(hit))}, which is gone. Its own text is still public; read it: does it tell what shall be private now?")


def load(root):
    data = {}
    for kind, folder in FOLDERS.items():
        data[kind] = []
        for f in sorted((root / "content" / folder).glob("*.json")):
            try:
                e = json.loads(f.read_text())
            except ValueError as err:
                raise Stop(f"{folder}/{f.name} is not valid JSON: {err}")
            if e.get("id") != f.stem:
                raise Stop(f"{folder}/{f.name}: the id inside is \"{e.get('id')}\".")
            data[kind].append(e)
        data[kind].sort(key=lambda e: (e.get("date", ""), e.get("time", ""), e["id"]))
    return data


def check_all(root):
    data = load(root)
    used = set()
    known = {e["id"] for v in data.values() for e in v}
    for v in data.values():
        for e in v:
            for i in [*e.get("shows", []), *(e[f] for f in ("before", "card") if e.get(f))]:
                if i not in known:
                    raise Stop(f"{e['id']} points to \"{i}\", but there is no such entry.")
    for kind, entries in data.items():
        for e in entries:
            check_entry(root, kind, e, f"{FOLDERS[kind]}/{e['id']}")
            p = e.get("picture")
            if p:
                for v in [f"{p['name']}-{w}.webp" for w in p["widths"]] + ([f"{p['name']}-veil.webp"] if e.get("sensitive") else []):
                    if not (root / "pics" / v).is_file():
                        raise Stop(f"{FOLDERS[kind]}/{e['id']}: the picture pics/{v} is missing.")
                    used.add(v)
    clips = {f"{e['video']['name']}.mp4" for v in data.values() for e in v if e.get("video")}
    there = {f.name for f in (root / "clips").glob("*")}
    if clips != there:
        raise Stop(f"clips/ and the entries do not match: {', '.join(sorted(clips ^ there))}.")
    for f in (root / "pics").glob("*"):
        if f.name not in used:
            raise Stop(f"pics/{f.name} belongs to no entry.")
        head = f.read_bytes()
        if b"EXIF" in head[:64] or b"XMP " in head[-4096:] or b"EXIF" in head[-4096:]:
            raise Stop(f"pics/{f.name} still carries metadata.")
    for f in git("ls-files", "-co", "--exclude-standard", cwd=root).stdout.splitlines():
        if f.endswith((".md", ".html", ".json", ".css", ".js", ".sh", ".py", ".txt", ".svg", ".xml")) \
                and f not in ("tools/showcase.py", "assets/fonts/OFL.txt") and (root / f).exists():
            refuse_private((root / f).read_text(errors="ignore"), f)
    return data


# ---------------------------------------------------------------- pictures
def size_of(path):
    out = run("magick", "identify", "-format", "%w %h\n", str(path) + "[0]", ok=True)
    if out.returncode or not out.stdout.strip():
        raise Stop(f"{pathlib.Path(path).name} is not a picture that can be read.")
    return tuple(int(x) for x in out.stdout.split()[:2])


def make_picture(root, source, name, crop=None, sensitive=False, *, engine=False, small=False):
    src = pathlib.Path(source).expanduser()
    if not src.is_file():
        raise Stop(f"There is no picture at {source}.")
    if "Epic Games" in str(src):
        raise Stop("Pictures of the engine maker are not ours to publish.")
    w, h = size_of(src)
    if crop:
        m = re.fullmatch(r"(\d+)x(\d+)\+(\d+)\+(\d+)", crop)
        if not m or int(m[1]) + int(m[3]) > w or int(m[2]) + int(m[4]) > h:
            raise Stop(f"--crop {crop} does not fit into {w}x{h}. It has to look like 900x1000+0+0.")
        w, h = int(m[1]), int(m[2])
    minimum = 1920 if engine and not small else 800
    if w < minimum:
        hint = " Use --small for a deliberate exception." if minimum == 1920 else ""
        raise Stop(f"{src.name} is only {w} wide. At least {minimum} is needed.{hint}")
    widths = [min(w, 960)]
    if w > 960:
        widths.append(min(w, 1920))
    if w > 2560:
        widths.append(min(w, 3840))
    (root / "pics").mkdir(exist_ok=True)
    for width in widths:
        cmd = ["cwebp", "-quiet", "-m", "6", "-metadata", "none", "-sharp_yuv"]
        if crop:
            cmd += ["-crop", m[3], m[4], m[1], m[2]]
        if width != w:
            cmd += ["-resize", width, 0]
        target = root / "pics" / f"{name}-{width}.webp"
        if width <= 1920:
            run(*cmd, "-q", 84, src, "-o", target)
        else:
            # Keep the grain when the first encode fits. Target slightly below the cap
            # on retry because the encoder's size search is approximate.
            run(*cmd, "-q", 92, src, "-o", target)
            if target.stat().st_size > 2_500_000:
                run(*cmd, "-size", 2_400_000, "-pass", 8, src, "-o", target)
            if target.stat().st_size > 2_500_000:
                raise Stop(f"{src.name}: the {width}-wide WebP still exceeds 2.5 MB.")
    for f in (root / "pics").glob(f"{name}-*.webp"):      # sizes of an earlier picture with this name
        if (n := re.fullmatch(re.escape(name) + r"-(\d+)\.webp", f.name)) and int(n[1]) not in widths:
            f.unlink()
    if sensitive:
        big = root / "pics" / f"{name}-{widths[0]}.webp"
        run("magick", big, "-resize", "24x", "-blur", "0x2", "-modulate", "55,45", "-strip", "-quality", "60", root / "pics" / f"{name}-veil.webp")
    return {"name": name, "widths": widths, "w": w, "h": h}


def make_video(root, source, name):
    """A small web copy without sound and without metadata."""
    src = pathlib.Path(source).expanduser()
    if not src.is_file():
        raise Stop(f"There is no video at {source}.")
    if float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src).stdout) > 120:
        raise Stop(f"{src.name} is longer than two minutes.")
    out = root / "clips" / f"{name}.mp4"
    out.parent.mkdir(exist_ok=True)
    for crf in (25, 28, 31):
        run("nice", "-n", "15", "ffmpeg", "-v", "error", "-y", "-i", src, "-map", "0:v:0", "-an", "-map_metadata", "-1", "-map_chapters", "-1",
            "-vf", "scale='min(1280,iw)':-2", "-c:v", "libx264", "-threads", "2", "-preset", "medium", "-crf", crf, "-pix_fmt", "yuv420p", "-movflags", "+faststart", out)
        if out.stat().st_size <= 8_000_000:
            break
    else:
        raise Stop(f"{src.name} is still {out.stat().st_size / 1e6:.0f} MB as a web copy, at most 8 fit. Cut it shorter.")
    w, h = run("ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", out).stdout.strip().split(",")[:2]
    return {"name": name, "w": int(w), "h": int(h)}


# ---------------------------------------------------------------- publishing
def take_lock():
    end = time.time() + 180
    told = False
    while True:
        try:
            LOCK.mkdir()
            (LOCK / "pid").write_text(str(os.getpid()))
            return
        except FileExistsError:
            try:
                pid = int((LOCK / "pid").read_text())
                os.kill(pid, 0)
            except (OSError, ValueError):
                # the owner is gone, or has not written its number yet
                try:
                    if time.time() - LOCK.stat().st_mtime > 5:
                        drop_lock()
                        continue
                except OSError:
                    continue
            if not told:
                print("Somebody else is publishing. Waiting.", file=sys.stderr)
                told = True
            if time.time() > end:
                raise Stop("Another agent has held the lock for three minutes. Nothing was changed. Try again later.")
            time.sleep(0.4)


def drop_lock():
    (LOCK / "pid").unlink(missing_ok=True)
    try:
        LOCK.rmdir()
    except OSError:
        pass


def pages_of(root):
    spec = importlib.util.spec_from_file_location("pages", root / "tools" / "pages.py")
    pages = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(pages)
    return pages


def build(root):
    pages_of(root).write(root, load(root), systems(root))


def log_of(root):
    """What the Progress page shows, as {id: everything of the entry}."""
    return {r["id"]: r for r in pages_of(root).log_rows(load(root))}


def tell_log(before, after, loud):
    """Nothing gets published past the Progress page: a new picture has to stand in the log, and the tool says what was added."""
    seen = {i for r in after.values() for i in [*(q["id"] for q in r["shots"]), *r.get("twins", [])]}
    for i in loud:
        if i not in seen:
            raise Stop(f"\"{i}\" gets a new picture, but the Progress page would not show it. Add a milestone with \"shows\": [\"{i}\"] in the same batch, "
                       "or give the line \"quiet\": true if the picture only repeats something.")
    new = [r for i, r in after.items() if i not in before]
    print(f"Progress page: {len(new)} new" + (": " + "; ".join(r["title"] for r in new) if new else ". Nothing in this change is a fix, a new thing or a picture."))


def publish(change, message, dry=False):
    """change(root) edits a fresh worktree of the newest state. It may run more than once, if somebody pushed meanwhile."""
    take_lock()
    tree = pathlib.Path(tempfile.mkdtemp(prefix="showcase-")) / "site"
    try:
        for attempt in range(5):
            r = git("fetch", "-q", "origin", "main", ok=True)
            if r.returncode:
                raise Stop("GitHub cannot be reached. Nothing was changed.")
            git("worktree", "prune")
            git("worktree", "add", "-q", "--detach", tree, "origin/main")
            before = log_of(tree) if (tree / "progress.html").exists() else {}
            loud = change(tree) or []
            build(tree)
            check_all(tree)
            tell_log(before, log_of(tree), loud)
            git("add", "-A", cwd=tree)
            files = git("diff", "--cached", "--name-only", cwd=tree).stdout.split()
            if not files:
                raise Stop("That changes nothing: the site says so already.")
            if dry:
                print("DRY RUN. Everything passed, nothing was published. It would change:")
                print("  " + "\n  ".join(files))
                return
            refuse_private(message, "The title")
            git("commit", "-q", "-m", message, cwd=tree)
            if git("push", "-q", "origin", "HEAD:main", cwd=tree, ok=True).returncode == 0:
                git("fetch", "-q", "origin", "main")
                back = git("pull", "-q", "--rebase", "origin", "main", ok=True)
                if back.returncode:
                    print("Note: the clone has unpublished changes of its own and was not updated. The site is fine.", file=sys.stderr)
                print("Published. Visible in about a minute: https://infallgame.com/")
                return
            git("worktree", "remove", "--force", tree)
            time.sleep(1 + attempt)
        raise Stop("GitHub refused five times. Nothing was changed.")
    finally:
        if tree.exists():
            git("worktree", "remove", "--force", tree, ok=True)
        try:
            tree.parent.rmdir()
        except OSError:
            pass
        drop_lock()


# ---------------------------------------------------------------- entries
def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48].strip("-")


def set_gallery(entry, at):
    if entry.get("picture") and entry.get("kind") == "engine":
        entry.setdefault("gallery", "auto")
        if entry["gallery"] == "auto":
            entry["gallery_at"] = at.replace(tzinfo=None).isoformat(timespec="microseconds")


def add(root, kind, raw):
    e = {k: v for k, v in raw.items() if v not in (None, False) and k not in ("crop", "replace", "quiet", "small", "no_gallery")}
    t = now()
    if "time" not in e:
        e["time"] = t.strftime("%H:%M") if e.get("date", t.date().isoformat()) == t.date().isoformat() else "12:00"
    e.setdefault("date", t.date().isoformat())
    if kind == "issue":
        e.setdefault("state", "open")
    if isinstance(e.get("shows"), str):
        e["shows"] = [i.strip() for i in e["shows"].split(",") if i.strip()]
    name = e.get("scene") if kind == "number" else e.get("title")
    if not name:
        raise Stop(f"This {kind} lacks a {'scene' if kind == 'number' else 'title'}.")
    if "id" not in e:
        first = {"state": e.get("system", ""), "number": e["date"] + "-" + e["time"].replace(":", "")}.get(kind, "")
        e["id"] = slug(f"{first} {e.get('mode', '')} {name}")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,79}", e["id"]):
        raise Stop(f"The id \"{e['id']}\" may only have a-z, 0-9 and hyphens.")
    path = root / "content" / FOLDERS[kind] / f"{e['id']}.json"
    if path.exists():
        raise Stop(f"There is already a {kind} \"{e['id']}\". Change it with `edit {e['id']} field=value`, or give another --id.")
    for k, f in FOLDERS.items():
        if k != kind and (root / "content" / f / f"{e['id']}.json").exists():
            raise Stop(f"The id \"{e['id']}\" already belongs to a {k}. Choose another title, or give another --id.")
    e = {"id": e.pop("id"), **e}
    if raw.get("no_gallery"):
        e["gallery"] = "off"
    set_gallery(e, t)
    check_entry(root, kind, e)
    if e.get("picture"):
        e["picture"] = make_picture(root, e["picture"], e["id"], raw.get("crop"), e.get("sensitive"),
                                    engine=e.get("kind") == "engine", small=raw.get("small"))
    if e.get("video"):
        e["video"] = make_video(root, e["video"], e["id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(e, indent=2, ensure_ascii=False) + "\n")
    return e


def find(root, ident):
    hits = [(k, root / "content" / f / f"{ident}.json") for k, f in FOLDERS.items() if (root / "content" / f / f"{ident}.json").exists()]
    if not hits:
        near = [e["id"] for v in load(root).values() for e in v if slug(ident)[:8] in e["id"]][:5]
        raise Stop(f"There is no entry \"{ident}\"." + (f" Did you mean: {', '.join(near)}?" if near else " `list` shows them all."))
    return sorted(hits, key=lambda h: h[0] == "card")[0]      # a card is changed in the project, so the other one is meant


def edit(root, ident, options, only=None):
    kind, path = find(root, ident)
    if only and kind != only:
        raise Stop(f"\"{ident}\" is a {kind}, not an {only}.")
    if kind == "card" and set(options) - {"gallery", "gallery_text", "place", "no_gallery"}:
        raise Stop(f"\"{ident}\" is a card of the roadmap. Change it with tools/road.sh in the project; it comes here by itself.")
    e = json.loads(path.read_text())
    changes = {k: v for k, v in options.items() if k not in ("quiet", "small", "no_gallery")}
    small = str(options.get("small", False)).lower() in ("yes", "true", "1")
    if str(options.get("no_gallery", False)).lower() in ("yes", "true", "1"):
        changes["gallery"] = "off"
    t = now()
    if kind == "issue" and changes.get("state") == "solved" and e["state"] != "solved":
        day = changes.get("solved", t.date().isoformat())
        changes = {"solved": day, "solved_time": t.strftime("%H:%M") if day == t.date().isoformat() else "12:00", **changes}
    for k, v in changes.items():
        if k == "id":
            raise Stop("The id cannot be changed.")
        if k == "picture" and v:
            v = make_picture(root, v, ident, sensitive=changes.get("sensitive", e.get("sensitive")),
                             engine=changes.get("kind", e.get("kind")) == "engine", small=small)
        elif k == "video":
            v = make_video(root, v, ident) if v else (root / "clips" / f"{ident}.mp4").unlink(missing_ok=True)
        elif k == "shows" and isinstance(v, str):
            v = [i.strip() for i in v.split(",") if i.strip()]
        elif k in ("sensitive", "front", "release", "after"):
            v = str(v).lower() in ("yes", "true", "1")
            if k == "sensitive" and v != bool(e.get(k)):
                raise Stop("To change `sensitive`, remove the entry and add it again with its picture.")
        elif k == "ms":
            v = number(v)
        if v in ("", False, None):
            e.pop(k, None)
        else:
            e[k] = v
    if "gallery" in changes and not e.get("gallery"):
        e["gallery"] = "off"      # preserve the meaning of edit ID gallery=
    if "gallery" not in changes and (not e.get("picture") or e.get("kind") != "engine") and e.get("gallery") != "off":
        e.pop("gallery", None)
    if changes.get("gallery") == "auto" or changes.get("picture"):
        set_gallery(e, t)
    if e.get("gallery") != "auto":
        e.pop("gallery_at", None)
    check_entry(root, kind, e)
    path.write_text(json.dumps(e, indent=2, ensure_ascii=False) + "\n")


def remove(root, ident):
    kind, path = find(root, ident)
    if kind == "card":
        raise Stop(f"\"{ident}\" is a card of the roadmap. Use tools/road.sh in the project.")
    p = json.loads(path.read_text()).get("picture")
    (root / "clips" / f"{ident}.mp4").unlink(missing_ok=True)
    if p:
        for v in [*p["widths"], "veil"]:
            (root / "pics" / f"{p['name']}-{v}.webp").unlink(missing_ok=True)
    path.unlink()


def set_system(root, ident, name=None, first=False, after=None):
    """Adds an area, renames it, or moves it. The order here is the order on the pages."""
    path = root / "content" / "systems.json"
    rows = json.loads(path.read_text())
    if not re.fullmatch(r"[a-z][a-z-]{1,23}", ident):
        raise Stop(f"The id \"{ident}\" may only have a-z and hyphens.")
    old = next((r for r in rows if r["id"] == ident), None)
    if not old and not name:
        raise Stop(f"\"{ident}\" is a new area, so it needs --name.")
    if name and len(name) > 40:
        raise Stop(f"The name has {len(name)} characters, at most 40 fit.")
    refuse_private(name or "", "The name")
    row = {**(old or {}), "id": ident, "name": name or old["name"]}
    at = rows.index(old) if old else len(rows)
    rows = [r for r in rows if r["id"] != ident]
    if after:
        ids = [r["id"] for r in rows]
        if after not in ids:
            raise Stop(f"--after is \"{after}\", but it has to be one of: {', '.join(ids)}.")
        at = ids.index(after) + 1
    rows.insert(0 if first else at, row)
    path.write_text("[\n" + ",\n".join("  " + json.dumps(r, ensure_ascii=False) for r in rows) + "\n]\n")


def number(s):
    try:
        return float(s)
    except ValueError:
        raise Stop(f"\"{s}\" is not a number.")


def deed_edit(root, row):
    edit(root, row.pop("id", ""), row)


def deed_solve(root, row):
    more = {k: row[k] for k in ("build", "where", "shows", "before", "system", "card") if row.get(k)}
    if row.get("date"):
        more["solved"] = row["date"]
    if row.get("time"):
        more["solved_time"] = row["time"]
    edit(root, row.get("id", ""), {"state": "solved", "how": row.get("how", ""), **more}, "issue")


# lines of a batch that change something instead of adding it
DEEDS = {
    "system": lambda root, row: set_system(root, row.get("id", ""), row.get("name"), row.get("first", False), row.get("after")),
    "edit": deed_edit,
    "solve": deed_solve,
    "remove": lambda root, row: remove(root, row.get("id", "")),
}


def parse_parts(s):
    out = []
    for piece in s.split(","):
        name, eq, ms = piece.partition("=")
        if not eq:
            raise Stop("--parts has to look like \"reflections=6.2, lamps=5.8\".")
        out.append({"name": name.strip(), "ms": number(ms)})
    return out


# ---------------------------------------------------------------- command line
class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Stop(f"{message}. `showcase.sh {self.prog.split()[-1]} --help` shows what it needs.".replace("showcase.sh showcase.sh", "showcase.sh"))


def main():
    p = Parser(prog="showcase.sh", description="Changes the public showcase of INFALL. One command, one entry, published at once.")
    sub = p.add_subparsers(dest="cmd", required=True, metavar="command", parser_class=Parser)
    ids = ", ".join(systems(CLONE))

    def cmd(name, text, picture=False, entry=True):
        s = sub.add_parser(name, help=text, description=text)
        s.add_argument("--dry-run", action="store_true", help="do everything except publish")
        if entry:
            s.add_argument("--date", help="2026-12-22, default today")
            s.add_argument("--time", help="14:05, US Central, default now")
            s.add_argument("--id", help="default: made from the title")
        if picture:
            s.add_argument("--picture", help="any picture file, at least 800 wide. Look at it at full size first")
            s.add_argument("--kind", choices=KINDS, help="engine = Unreal, mockup = Blender render, goal = where it should go, old = the Godot version")
            s.add_argument("--alt", help="what one really sees in the picture")
            s.add_argument("--crop", help="use only a part: WIDTHxHEIGHT+X+Y")
            s.add_argument("--sensitive", action="store_true", help="gore: blurred behind a warning until clicked")
            s.add_argument("--small", action="store_true", help="allow an engine picture under 1920 pixels wide")
            s.add_argument("--no-gallery", action="store_true", help="keep this picture out of the gallery")
            s.add_argument("--place", help="location shown in the gallery, for example Drouth")
        return s
    def logged(s, mark=None):
        s.add_argument("--card", metavar="ID", help="the card of the roadmap this belongs to")
        s.add_argument("--build", help="the build that has it, for example 7: \"In the game since build 7\"")
        s.add_argument("--where", choices=WHERES, help="if no build has it: test (default), unseen (nobody saw it on screen yet), render, trailer")
        s.add_argument("--before", metavar="ID", help="entry with the older picture: both stand side by side on the Progress page")
        s.add_argument("--shows", metavar="ID,ID", help="entries that belong to this one: their pictures stand here, and they get no line of their own")
        if mark:
            s.add_argument("--mark", choices=MARKS, required=mark == "must", help="on the Progress page: new, fixed, better, work (needs a picture or a number), none (plans, orders)")
    s = cmd("state", "How a system looks now. The state before it stays under Then and now", True)
    s.add_argument("--system", required=True, help=ids)
    s.add_argument("--title", required=True), s.add_argument("--text", required=True)
    s.add_argument("--front", action="store_true", help="show this one under Now even if a newer or a more real picture exists")
    s.add_argument("--video", help="a clip up to two minutes. The web copy has no sound; --picture is its still frame")
    logged(s, "may")
    s = cmd("issue", "Something is wrong", True)
    s.add_argument("--category", required=True, help=", ".join(CATEGORIES))
    s.add_argument("--priority", required=True, help=", ".join(PRIORITIES))
    s.add_argument("--title", required=True)
    s.add_argument("--wrong", required=True, help="what is wrong"), s.add_argument("--seen", required=True, help="how one notices it")
    s.add_argument("--plan", required=True, help="what is planned")
    s = cmd("work", "An issue is being worked on", entry=False)
    s.add_argument("ident", metavar="id"), s.add_argument("--plan", help="new plan, if it changed")
    s = cmd("solve", "An issue is solved", entry=False)
    s.add_argument("ident", metavar="id"), s.add_argument("--how", required=True, help="what solved it and how one can see that")
    s.add_argument("--date"), s.add_argument("--time"), logged(s)
    s = cmd("cards", "The public part of the roadmap. tools/road.sh in the project calls this by itself", entry=False)
    s.add_argument("file")
    s = cmd("number", "A measured frame time")
    s.add_argument("--scene", required=True, help="write the same scene in the same words, then the points join up")
    s.add_argument("--ms", required=True), s.add_argument("--size", required=True, help="3456x2234")
    s.add_argument("--inner", help="inner size in percent, 50")
    s.add_argument("--text", required=True, help="what exactly was measured, and what was missing in the scene")
    s.add_argument("--parts", help="\"reflections=6.2, lamps=5.8\"")
    s.add_argument("--mode", help="picture mode in the settings, for example Beauty: the modes of a scene stand side by side")
    s.add_argument("--target", type=int, help="frame rate this mode should reach: 30, 40 or 60")
    s = cmd("milestone", "Something new, fixed or better, for the Progress page and the timeline", True)
    s.add_argument("--title", required=True), s.add_argument("--text", required=True)
    s.add_argument("--system", help=ids + ", " + ", ".join(EXTRA_AREAS))
    s.add_argument("--video", help="a clip; --picture is its still frame"), s.add_argument("--release", action="store_true", help="a new build: stands there as a large heading")
    logged(s, "must")
    s = cmd("edit", "Change fields of an entry: edit <id> text=\"...\" priority=high", entry=False)
    s.add_argument("ident", metavar="id"), s.add_argument("change", nargs="+", metavar="field=value")
    s.add_argument("--small", action="store_true", help="allow a replacement engine picture under 1920 pixels wide")
    s.add_argument("--no-gallery", action="store_true", help="keep this picture out of the gallery")
    s = cmd("remove", "Take an entry and its pictures off the site", entry=False)
    s.add_argument("ident", metavar="id")
    s = cmd("system", "Add an area such as \"Trading\", rename it or move it. Its place in the list is its place on the pages", entry=False)
    s.add_argument("ident", metavar="id"), s.add_argument("--name")
    s.add_argument("--first", action="store_true", help="before all others: its picture is the large one under Now")
    s.add_argument("--after", metavar="id", help="right after this area")
    s = cmd("batch", "Several entries in one go: a file with one JSON object per line, each with \"add\": state, issue, ...", entry=False)
    s.add_argument("file")
    s = cmd("rebuild", "Build the pages again, after a change to the design was pushed", entry=False)
    s = sub.add_parser("list", help="Show the entries: list, list issue, list card ...")
    s.add_argument("what", nargs="?", choices=list(FOLDERS))
    sub.add_parser("check", help="Check everything that is in the clone")
    sub.add_parser("help", help="Show this")

    if len(sys.argv) < 2 or sys.argv[1] == "help":
        return p.print_help()
    a = p.parse_args()
    if a.cmd == "list":
        for kind, entries in load(CLONE).items():
            if a.what in (None, kind):
                for e in entries:
                    note = {"state": lambda: f"{e['system']}, {e.get('kind', 'no picture')}", "issue": lambda: f"{e['priority']}, {e['state']}, {e['category']}",
                            "card": lambda: e["state"], "number": lambda: f"{e['ms']} ms", "milestone": lambda: e["time"]}[kind]()
                    print(f"{kind:<10}{e['date']}  {e['id']:<52}{note}")
        return
    if a.cmd == "check":
        data = check_all(CLONE)
        print("All fine: " + ", ".join(f"{len(v)} {FOLDERS[k]}" for k, v in data.items()) + ".")
        return
    if a.cmd in FOLDERS:
        raw = {k: v for k, v in vars(a).items() if k not in ("cmd", "dry_run")}
        if a.cmd == "number":
            raw["ms"] = number(raw["ms"])
            raw["inner"] = number(raw["inner"]) if raw["inner"] else None
            raw["parts"] = parse_parts(raw["parts"]) if raw["parts"] else None
        publish(lambda root: [add(root, a.cmd, raw)["id"]] if raw.get("picture") and a.cmd in ("state", "milestone") else (add(root, a.cmd, raw), [])[1], f"{a.cmd.capitalize()}: {raw.get('title') or raw.get('scene')}", a.dry_run)
    elif a.cmd == "work":
        publish(lambda root: edit(root, a.ident, {"state": "in work", **({"plan": a.plan} if a.plan else {})}, "issue"), f"In work: {a.ident}", a.dry_run)
    elif a.cmd == "solve":
        publish(lambda root: deed_solve(root, {"id": a.ident, **{k: v for k, v in vars(a).items() if k in ("how", "date", "time", "build", "where", "before", "card") and v},
                                              **({"shows": a.shows.split(",")} if a.shows else {})}), f"Solved: {a.ident}", a.dry_run)
    elif a.cmd == "edit":
        if any("=" not in c for c in a.change):
            raise Stop("Changes have to look like field=value.")
        changes = dict(c.split("=", 1) for c in a.change)
        if a.small:
            changes["small"] = True
        if a.no_gallery:
            changes["no_gallery"] = True
        publish(lambda root: (edit(root, a.ident, changes), [a.ident] if changes.get("picture") and not changes.get("quiet") else [])[1], f"Edit: {a.ident}", a.dry_run)
    elif a.cmd == "remove":
        publish(lambda root: remove(root, a.ident), f"Remove: {a.ident}", a.dry_run)
    elif a.cmd == "system":
        publish(lambda root: set_system(root, a.ident, a.name, a.first, a.after), f"Area: {a.name or a.ident}", a.dry_run)
    elif a.cmd == "cards":
        cards = json.loads(pathlib.Path(a.file).read_text())
        publish(lambda root: put_cards(root, json.loads(json.dumps(cards))), "Roadmap: bring the cards up to date", a.dry_run)
    elif a.cmd == "rebuild":
        publish(lambda root: None, "Rebuild the pages", a.dry_run)
    elif a.cmd == "batch":
        try:
            rows = [json.loads(x) for x in pathlib.Path(a.file).read_text().splitlines() if x.strip()]
        except (OSError, ValueError) as err:
            raise Stop(f"{a.file} cannot be read: {err}")

        def all_rows(root):
            loud = []
            for i, row in enumerate(rows, 1):
                row = dict(row)
                kind = row.pop("add", None)
                if kind in ("goal", "card"):
                    raise Stop(f"Line {i}: plans live on the roadmap now. Use tools/road.sh add in the project; the site follows by itself.")
                if kind not in FOLDERS and kind not in DEEDS:
                    raise Stop(f"Line {i}: \"add\" has to be one of {', '.join([*(k for k in FOLDERS if k != 'card'), *DEEDS])}.")
                if row.get("picture") and not row.get("quiet") and kind in ("edit", "state", "milestone") and row.get("mark") != "none":
                    loud.append(row.get("id") or slug(f"{row.get('system', '') if kind == 'state' else ''} {row.get('title', '')}"))
                try:
                    if kind in DEEDS:
                        DEEDS[kind](root, row)
                    else:
                        add(root, kind, row)
                except Stop as s:
                    raise Stop(f"Line {i}: {s}")
            return loud
        publish(all_rows, f"Add {len(rows)} entries", a.dry_run)


if __name__ == "__main__":
    os.umask(0o022)
    try:
        main()
    except Stop as s:
        print(f"STOPPED: {s}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("STOPPED: interrupted. Nothing was changed.", file=sys.stderr)
        sys.exit(130)
