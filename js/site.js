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

$$("[data-unveil]").forEach(b => b.addEventListener("click", () => {
  const box = b.closest(".sensitive");
  $$("img[data-src]", box).forEach(i => {
    i.alt = i.dataset.alt;
    if (i.dataset.srcset.includes(" ")) i.srcset = i.dataset.srcset;
    i.src = i.dataset.src;
    delete i.dataset.src;
  });
  b.closest(".veil").remove();
  box.querySelector("input")?.focus();
}));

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
  if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
  e.preventDefault();
  const box = document.createElement("dialog"), close = document.createElement("button"), pic = new Image();
  box.className = "large"; close.type = "button"; close.textContent = "Close";
  pic.src = a.href; pic.alt = a.querySelector("img").alt;
  box.append(close, pic);
  box.addEventListener("click", () => box.close());
  box.addEventListener("close", () => { box.remove(); a.focus({ preventScroll: true }); });
  document.body.append(box);
  box.showModal();
});
