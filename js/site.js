// No framework, no tracking. The pages work without this file; it adds the sliders, the filters and the veil.
const $$ = (s, r = document) => [...r.querySelectorAll(s)];

$$(".slider").forEach(box => {
  const range = box.querySelector("input");
  const set = () => box.style.setProperty("--p", range.value + "%");
  range.addEventListener("input", set);
  set();
  const part = box.closest(".compare"), left = box.querySelector(".a img"), tag = box.querySelector(".tag.left");
  const picks = $$(".strip button", part);
  picks.forEach(b => b.addEventListener("click", () => {
    picks.forEach(o => o.setAttribute("aria-pressed", o === b));
    const d = b.dataset;
    if (left.dataset.src) {           // still veiled: change what will be shown
      left.dataset.src = d.src; left.dataset.srcset = d.big; left.dataset.alt = d.alt;
    } else {
      left.removeAttribute("srcset"); left.src = d.big; left.alt = d.alt;
    }
    tag.className = `tag ${d.kind} left`;
    tag.textContent = d.label;
    part.querySelector(".was h3").textContent = d.title;
    part.querySelector(".t-text").textContent = d.text;
    part.querySelector(".t-when").textContent = d.when;
  }));
});

document.addEventListener("click", e => {
  const b = e.target.closest?.("[data-unveil]");
  if (!b) return;
  const box = b.closest(".sensitive");
  $$("img[data-src]", box).forEach(i => {
    i.alt = i.dataset.alt;
    if (i.dataset.srcset.includes(" ")) i.srcset = i.dataset.srcset;
    i.src = i.dataset.src;
    delete i.dataset.src;
  });
  const picture = b.closest("[data-picture]");
  b.closest(".veil").remove();
  if (picture) {
    const link = document.createElement("a");
    link.className = "pic";
    link.href = picture.dataset.picture;
    link.append(picture.querySelector("img"));
    picture.replaceWith(link);
    link.focus({ preventScroll: true });
  } else {
    box.querySelector("input")?.focus();
  }
});

const filters = document.querySelector(".filters");
if (filters) {
  const want = Object.fromEntries(new URLSearchParams(location.hash.slice(1)));
  const issues = $$(".issue"), buttons = $$("button", filters);
  const show = () => {
    let n = 0;
    issues.forEach(i => {
      i.hidden = !["priority", "state", "category"].every(f => !want[f] || i.dataset[f] === want[f]);
      n += !i.hidden;
    });
    buttons.forEach(b => b.setAttribute("aria-pressed", (want[b.dataset.f] || "") === b.dataset.v));
    document.getElementById("hits").textContent = `${n} of ${issues.length} shown`;
    document.querySelector(".empty").hidden = n > 0;
  };
  const go = () => {
    const q = new URLSearchParams(Object.entries(want).filter(([k, v]) => v && ["priority", "state", "category"].includes(k)));
    history.replaceState(null, "", q.size ? "#" + q : location.pathname);
    show();
  };
  buttons.forEach(b => b.addEventListener("click", () => { want[b.dataset.f] = b.dataset.v; go(); }));
  document.querySelector("[data-reset]").addEventListener("click", () => { for (const k in want) delete want[k]; go(); });
  filters.hidden = false;
  show();
}

// Progress: marks, pictures and areas. Without this file everything is simply shown.
const bar = document.querySelector(".logbar");
if (bar) {
  const rows = $$(".entry"), days = $$(".day"), buttons = $$("button", bar), area = bar.querySelector("select");
  const read = () => Object.fromEntries(new URLSearchParams(location.hash.includes("=") ? location.hash.slice(1) : ""));
  let want = read();
  const show = () => {
    let n = 0;
    rows.forEach(r => { r.hidden = !["mark", "pics", "area"].every(f => !want[f] || r.dataset[f] === want[f]); n += !r.hidden; });
    days.forEach(d => { d.hidden = !d.querySelector(".entry:not([hidden])"); });
    buttons.forEach(b => b.setAttribute("aria-pressed", b.dataset.f ? want[b.dataset.f] === b.dataset.v : !want.mark && !want.pics));
    area.value = want.area || "";
    bar.querySelector("[role=status]").textContent = `${n} of ${rows.length} shown`;
    document.querySelector(".empty").hidden = n > 0;
  };
  const go = () => { const q = new URLSearchParams(Object.entries(want).filter(([, v]) => v)); history.replaceState(null, "", q.size ? "#" + q : location.pathname); show(); };
  buttons.forEach(b => b.addEventListener("click", () => {
    const { f, v } = b.dataset;
    if (!f) { delete want.mark; delete want.pics; } else if (want[f] === v) delete want[f]; else want[f] = v;
    go();
  }));
  area.addEventListener("change", () => { want.area = area.value; go(); });
  document.querySelector("[data-reset]").addEventListener("click", () => { want = {}; go(); });
  addEventListener("hashchange", () => { want = read(); show(); });
  bar.hidden = false;
  show();
}

// A picture opens large on the same page. Without this file its link opens the file.
document.addEventListener("click", e => {
  const a = e.target.closest?.("a.pic");
  if (!a || e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button ||
      typeof HTMLDialogElement === "undefined" || typeof HTMLDialogElement.prototype.showModal !== "function") return;
  e.preventDefault();
  const box = document.createElement("dialog"), close = document.createElement("button"), pic = new Image();
  box.className = "large"; close.type = "button"; close.textContent = "Close"; close.autofocus = true;
  pic.src = a.href; pic.alt = a.querySelector("img").alt;
  box.setAttribute("aria-label", pic.alt || "Full-size picture");
  box.append(close, pic);
  close.addEventListener("click", () => box.close());
  box.addEventListener("click", e => { if (e.target === box) box.close(); });
  box.addEventListener("close", () => { box.remove(); a.focus({ preventScroll: true }); });
  document.body.append(box);
  box.showModal();
});

// Next has become the Roadmap: keep the place somebody had linked to.
const gone = document.getElementById("gone");
if (gone) location.replace("roadmap.html" + (location.hash.length > 1 ? "#card=" + location.hash.slice(1) : ""));

// Roadmap: columns or list, filters, search, one column at a time on a phone, and fresh cards every minute.
let board = document.getElementById("board");
if (board) {
  const bar = document.querySelector(".roadbar"), tabs = document.querySelector(".tabs"), search = bar.querySelector("input"), picks = $$("select", bar);
  const calm = matchMedia("(prefers-reduced-motion: reduce)"), KEYS = ["q", "area", "build", "order", "view", "col", "card"];
  const read = () => Object.fromEntries([...new URLSearchParams(location.hash.slice(1))].filter(([k]) => KEYS.includes(k)));
  let want = read(), box = null, waiting = null;
  document.documentElement.classList.add("live");
  const show = () => {
    const words = (want.q || "").toLowerCase().split(/\s+/).filter(Boolean);
    let n = 0, first = "";
    $$(".col", board).forEach(c => {
      let k = 0;
      $$(".card", c).forEach(d => {
        d.hidden = !["area", "build", "order"].every(f => !want[f] || d.dataset[f] === want[f]) || !words.every(w => d.dataset.words.includes(w));
        k += !d.hidden;
      });
      n += k;
      if (k && !first) first = c.dataset.col;
      c.querySelector(".count").textContent = k;
      tabs.querySelector(`[data-tab="${c.dataset.col}"] .count`).textContent = k;
    });
    const filtered = words.length || want.area || want.build || want.order;
    const col = want.col || (filtered ? first : "") || "in-work";
    $$(".col", board).forEach(c => c.classList.toggle("on", c.dataset.col === col));
    $$("button", tabs).forEach(b => b.setAttribute("aria-pressed", b.dataset.tab === col));
    $$("[data-view]", bar).forEach(b => b.setAttribute("aria-pressed", b.dataset.view === (want.view || "")));
    board.classList.toggle("list", want.view === "list");
    if (document.activeElement !== search) search.value = want.q || "";
    picks.forEach(p => { p.value = want[p.dataset.f] || ""; });
    document.querySelector(".empty").hidden = n > 0;
  };
  const go = () => {
    const q = new URLSearchParams(Object.entries(want).filter(([, v]) => v));
    history.replaceState(null, "", q.size ? "#" + q : location.pathname);
    show();
  };
  const close = () => { if (box?.open) box.close(); };
  const open = id => {
    close();
    const card = document.getElementById(id), full = card?.querySelector(".full");
    if (!full || !board.contains(card)) return;
    const home = full.parentNode, head = document.createElement("h2"), end = document.createElement("button"), dialog = document.createElement("dialog");
    dialog.className = "sheet"; head.textContent = full.dataset.title; head.id = "sheet-title"; dialog.setAttribute("aria-labelledby", head.id);
    end.type = "button"; end.textContent = "Close"; end.className = "end";
    end.addEventListener("click", () => dialog.close());
    dialog.append(end, head, full);
    dialog.addEventListener("click", e => { if (e.target === dialog) dialog.close(); });
    dialog.addEventListener("close", () => {
      $$("video", full).forEach(v => v.pause());
      home.append(full); dialog.remove();
      if (box !== dialog) return;
      box = null;
      if (want.card === id) { delete want.card; go(); }
      if (waiting) { const w = waiting; waiting = null; swap(w); }
      document.getElementById(id)?.querySelector(".open").focus({ preventScroll: true });
    });
    box = dialog;
    document.body.append(dialog);
    dialog.showModal();
    want.card = id; go();
  };
  document.addEventListener("click", e => {
    const a = e.target.closest?.('a[href^="#card="]');
    if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
    e.preventDefault();
    open(a.hash.slice(6));
  });
  search.addEventListener("input", () => { want.q = search.value.trim(); delete want.col; go(); });
  picks.forEach(p => p.addEventListener("change", () => { want[p.dataset.f] = p.value; delete want.col; go(); }));
  $$("[data-view]", bar).forEach(b => b.addEventListener("click", () => { want.view = b.dataset.view; go(); }));
  $$("button", tabs).forEach(b => b.addEventListener("click", () => { want.col = b.dataset.tab; go(); }));
  document.querySelector("[data-reset]").addEventListener("click", () => { want = want.view ? { view: want.view } : {}; go(); });
  addEventListener("hashchange", () => { want = read(); show(); want.card ? open(want.card) : close(); });

  const place = () => new Map($$(".card", board).map(c => [c.id, { col: c.closest(".col").dataset.col, r: c.getBoundingClientRect() }]));
  const swap = page => {
    const fresh = page.getElementById("board"), was = place(), names = {};
    if (!fresh) return;
    board.replaceWith(fresh); board = fresh;
    const time = page.getElementById("changed"), old = document.getElementById("changed");
    old.dateTime = time.dateTime; old.textContent = time.textContent;
    show();
    let moved = 0;
    $$(".card", board).forEach(c => {
      const a = was.get(c.id), col = c.closest(".col").dataset.col;
      if (a && a.col === col) return;
      moved++;
      c.classList.add("fresh");
      const b = c.getBoundingClientRect();
      if (a?.r.width && b.width && !calm.matches) c.animate([{ transform: `translate(${a.r.left - b.left}px,${a.r.top - b.top}px)`, zIndex: 5 }, { transform: "none", zIndex: 5 }], { duration: 700, easing: "cubic-bezier(.2,.7,.2,1)" });
    });
    document.getElementById("live").textContent = moved ? `${moved} ${moved === 1 ? "card has" : "cards have"} just moved.` : "Just updated.";
  };
  const look = async () => {
    if (document.hidden || waiting) return;
    try {
      const news = await (await fetch("roadmap.json?" + Date.now(), { cache: "no-store" })).json();
      if (news.version === board.dataset.version) return;
      const text = await (await fetch("roadmap.html?" + Date.now(), { cache: "no-store" })).text();
      const page = new DOMParser().parseFromString(text, "text/html");
      if (page.getElementById("board")?.dataset.version === board.dataset.version) return;     // the page itself is not there yet
      if (box) waiting = page; else swap(page);
    } catch { /* offline: the next minute tries again */ }
  };
  setInterval(look, 60000);
  document.addEventListener("visibilitychange", look);
  bar.hidden = tabs.hidden = false;
  show();
  if (want.card) open(want.card);
}
