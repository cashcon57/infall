"""python3 -I tools/test_log.py   checks on a copy that nothing gets past the Progress page. Publishes nothing."""
import importlib.util, pathlib, shutil, sys, tempfile
HERE = pathlib.Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("showcase", HERE / "tools" / "showcase.py")
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)
failed = 0


def case(name, want, do):
    """want: None = goes through, else a piece of the sentence it has to stop with."""
    global failed
    with tempfile.TemporaryDirectory() as t:
        root = pathlib.Path(t) / "site"
        shutil.copytree(HERE, root, ignore=shutil.ignore_patterns(".git", "clips"))
        try:
            before = s.log_of(root)
            loud = do(root) or []
            for kind, entries in s.load(root).items():
                for e in entries:
                    s.check_entry(root, kind, e, e["id"])
            s.tell_log(before, s.log_of(root), loud)
            got = None
        except s.Stop as e:
            got = str(e)
    ok = got is None if want is None else got is not None and want in got
    failed += not ok
    print("ok  " if ok else "FAIL", name, "" if ok else f"-> {got}")


M = {"title": "Test entry for the log", "text": "The door opens.", "date": "2026-12-23", "time": "10:00"}
issue = next(e["id"] for e in s.load(HERE)["issue"] if e["state"] != "solved")
case("milestone without a mark", "mark", lambda r: s.add(r, "milestone", dict(M)) and [])
case("milestone without a system", "--system", lambda r: s.add(r, "milestone", dict(M, mark="new")) and [])
case("plan as in work", "in work", lambda r: s.add(r, "milestone", dict(M, mark="work", system="ships")) and [])
case("build and test at once", "in the game", lambda r: s.add(r, "milestone", dict(M, mark="new", system="ships", build="7", where="test")) and [])
case("shows something that does not exist", "no such entry", lambda r: s.add(r, "milestone", dict(M, mark="new", system="ships", shows=["not-there"])) and s.check_all(r))
case("new picture past the log", "Progress page would not show it", lambda r: [issue])
card = s.load(HERE)["card"][0]
case("an id that a card has already", "already belongs to a card", lambda r: s.add(r, "milestone", dict(M, title="Same id", id=card["id"], mark="new", system="ships")) and [])
case("a right milestone", None, lambda r: s.add(r, "milestone", dict(M, mark="new", system="ships")) and [])
case("a solved issue comes in by itself", None, lambda r: (s.deed_solve(r, {"id": issue, "how": "It works now."}), [] if issue in s.log_of(r) else [issue])[1])


def taken_back():
    """A card that other entries point to leaves the site whole: no page, no list and no link has it any more."""
    global failed
    with tempfile.TemporaryDirectory() as t:
        root = pathlib.Path(t) / "site"
        shutil.copytree(HERE, root, ignore=shutil.ignore_patterns(".git"))
        cards = s.load(root)["card"]
        tied = next(e["card"] for k in ("milestone", "issue", "state") for e in s.load(root)[k] if e.get("card"))
        for c in cards:
            c["needs"] = [i for i in c.get("needs", []) if i != tied]
            if not c["needs"]:
                del c["needs"]
        title = next(c["title"] for c in cards if c["id"] == tied)
        try:
            s.put_cards(root, [c for c in cards if c["id"] != tied])
            s.build(root)
            left = [f.name for f in [*root.glob("*.html"), root / "roadmap.json"] if f"card={tied}\"" in f.read_text() or f"id=\"{tied}\"" in f.read_text()]
            left += [f.name for f in root.glob("content/*/*.json") if f"\"{tied}\"" in f.read_text()]
            if title in (root / "roadmap.html").read_text() and len(title) > 12:
                left.append("title in roadmap.html")
            got = f"still in {left}" if left else None
        except s.Stop as e:
            got = str(e)
    failed += bool(got)
    print("FAIL" if got else "ok  ", f"a card that is taken back is gone everywhere ({tied})", got or "")


def pictures():
    """A smaller picture under an old name leaves no old size behind; an entry shows its before, its after and what it folds in, each once."""
    global failed
    with tempfile.TemporaryDirectory() as t:
        root = pathlib.Path(t) / "site"
        shutil.copytree(HERE, root, ignore=shutil.ignore_patterns(".git"))
        for n, size in (("wide", "1920x1080"), ("small", "1700x1000"), ("tall", "1200x1500")):
            s.run("magick", "-size", size, "gradient:red-blue", pathlib.Path(t) / f"{n}.png")
        s.make_picture(root, pathlib.Path(t) / "wide.png", "test-picture")
        s.make_picture(root, pathlib.Path(t) / "small.png", "test-picture")
        left = sorted(f.name for f in (root / "pics").glob("test-picture-*"))
        ok = left == ["test-picture-1700.webp", "test-picture-960.webp"]
        failed += not ok
        print("ok  " if ok else "FAIL", "a smaller picture leaves no old size behind", "" if ok else left)
        (root / "pics" / "test-picture-960.webp").unlink(), (root / "pics" / "test-picture-1700.webp").unlink()
        before = s.log_of(root)
        P = dict(M, mark="new", system="ships", kind="engine", where="test", small=True)
        for title, file, more in (("Log old", "wide", {}), ("Log side", "tall", {}), ("Log twin", "small", {"alt": "The new one"}), ("Log main", "small", {"alt": "The new one", "before": "log-old", "shows": ["log-side", "log-twin"]})):
            s.add(root, "milestone", {**P, "title": title, "alt": title, "picture": str(pathlib.Path(t) / f"{file}.png"), **more})
        s.build(root)
        s.tell_log(before, s.log_of(root), ["log-side", "log-twin", "log-main"])
        page = (root / "progress.html").read_text()
        entry = page[page.index('id="log-main"'):].split("</li>")[0]
        got = [n for n in ("log-old", "log-main", "log-side", "log-twin") if f"pics/{n}-960.webp" in entry]
        ok = got == ["log-old", "log-main", "log-side"]
        failed += not ok
        print("ok  " if ok else "FAIL", "before, after and folded pictures, each once", "" if ok else got)


def gallery():
    with tempfile.TemporaryDirectory() as t:
        root = pathlib.Path(t) / "site"
        shutil.copytree(HERE, root, ignore=shutil.ignore_patterns(".git"))
        large, small = (pathlib.Path(t) / name for name in ("large.png", "small.png"))
        s.run("magick", "-size", "4000x2250", "gradient:gray20-gray80", "-seed", "17", "+noise", "Gaussian", large)
        s.run("magick", "-size", "1700x956", "xc:gray", small)
        p = dict(M, mark="new", system="ships", kind="engine", where="test", alt="A test still")
        try:
            s.add(root, "milestone", dict(p, title="Tiny rejected", picture=str(small)))
        except s.Stop as err:
            assert "At least 1920" in str(err)
        else:
            raise AssertionError("A small engine picture was accepted without --small")
        first = s.add(root, "milestone", dict(p, title="Gallery wide", picture=str(large), place="Drouth"))
        assert first["picture"]["widths"] == [960, 1920, 3840]
        assert (root / "pics/gallery-wide-3840.webp").stat().st_size <= 2_500_000
        s.add(root, "milestone", dict(p, title="Gallery wounds", picture=str(small), small=True, sensitive=True))
        s.add(root, "milestone", dict(p, title="Gallery comparison", picture=str(small), small=True, no_gallery=True))
        s.add(root, "milestone", dict(p, title="Gallery mockup", picture=str(small), kind="mockup"))
        legacy = next(e for e in s.load(root)["milestone"] if e.get("kind") == "engine" and not e.get("gallery"))
        s.edit(root, legacy["id"], {"gallery": "auto", "place": "Drouth"})
        s.build(root)
        page = (root / "gallery.html").read_text()
        assert page.index('id="promo-pictures"') < page.index(f'id="{legacy["id"]}"') < page.index('id="gallery-wounds"') < page.index('id="gallery-wide"')
        assert 'id="gallery-comparison"' not in page and 'id="gallery-mockup"' not in page
        assert 'pics/gallery-wide-3840.webp 3840w' in page and 'href="pics/gallery-wide-3840.webp"' in page
        wounds = page.split('id="gallery-wounds"', 1)[1].split("</li>", 1)[0]
        assert ' src="pics/gallery-wounds-veil.webp"' in wounds and 'data-unveil' in wounds
        assert ' srcset=' not in wounds and 'data-srcset=' in wounds and 'loading="lazy"' in wounds
        assert 'href="progress.html#gallery-wide"' in page and "<span>Drouth</span>" in page
    print("ok   Gallery order, existing-entry opt-in, exclusion, sensitive warning and WebP variants")


taken_back()
pictures()
gallery()
sys.exit(failed)
