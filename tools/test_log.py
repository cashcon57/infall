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


taken_back()
sys.exit(failed)
