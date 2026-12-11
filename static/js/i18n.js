/* English <-> Kannada switch.
   Pages are written in English. In Kannada mode every text node and a few attributes are translated in the
   browser using the tables in i18n_kn.js; anything without a translation stays in English (never wrong, never blank).
   The choice is remembered in localStorage. */
(function () {
  const KN = window.SFA_KN || { exact: {}, patterns: [], subs: [] };
  const KEY = "sfa_lang";
  const ATTRS = ["placeholder", "title", "aria-label"];
  const SKIP_TAGS = new Set(["SCRIPT", "STYLE", "TEXTAREA", "CANVAS", "NOSCRIPT"]);
  const LATIN = /[A-Za-z]/;
  const subs = KN.subs.slice().sort((a, b) => b[0].length - a[0].length);

  let lang = "en";
  try { lang = localStorage.getItem(KEY) === "kn" ? "kn" : "en"; } catch (e) { /* storage blocked */ }

  const textOrig = new WeakMap(), textApplied = new WeakMap();
  const attrOrig = new WeakMap();           // element -> { attr: [original, applied] }
  let observer = null, titleOrig = null, titleApplied = null;

  function lookup(core, depth) {
    if (!LATIN.test(core)) return null;
    if (Object.prototype.hasOwnProperty.call(KN.exact, core)) return KN.exact[core];
    if (depth > 3) return null;
    const t = s => { const r = lookup(s, depth + 1); return r == null ? s : r; };
    for (const [re, fn] of KN.patterns) {
      const m = core.match(re);
      if (m) { const out = fn(t, ...m.slice(1)); if (out != null) return out; }
    }
    let changed = core;
    for (const [en, kn] of subs) if (changed.includes(en)) changed = changed.split(en).join(kn);
    if (changed !== core) {
      // translate what is left of a mixed message sentence by sentence
      return changed;
    }
    return null;
  }

  // Public helper for strings built in JavaScript (chart labels, confirm boxes)
  function tr(s) {
    if (lang !== "kn" || typeof s !== "string") return s;
    const core = s.trim();
    const out = lookup(core, 0);
    return out == null ? s : s.replace(core, out);
  }

  function skipText(node) {
    const p = node.parentElement;
    return !p || SKIP_TAGS.has(p.tagName) || p.closest(".user-data, .notranslate");
  }

  function doText(node) {
    if (skipText(node)) return;
    if (textApplied.get(node) === node.data) return;       // already ours
    const m = node.data.match(/^(\s*)([\s\S]*?)(\s*)$/);
    if (!m[2]) return;
    const out = lookup(m[2], 0);
    textOrig.set(node, node.data);
    if (out == null) { textApplied.delete(node); return; }
    const next = m[1] + out + m[3];
    textApplied.set(node, next);
    node.data = next;
  }

  function doAttrs(el) {
    if (!el.getAttribute) return;
    for (const a of ATTRS) {
      const v = el.getAttribute(a);
      if (v == null) continue;
      const rec = (attrOrig.get(el) || {})[a];
      if (rec && rec[1] === v) continue;
      const out = lookup(v.trim(), 0);
      const store = attrOrig.get(el) || {};
      store[a] = [v, out == null ? v : out];
      attrOrig.set(el, store);
      if (out != null) el.setAttribute(a, out);
    }
  }

  function walk(root) {
    if (root.nodeType === 3) { doText(root); return; }
    if (root.nodeType !== 1) return;
    if (SKIP_TAGS.has(root.tagName)) return;
    doAttrs(root);
    const w = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
    let n;
    while ((n = w.nextNode())) {
      if (n.nodeType === 3) doText(n); else if (!SKIP_TAGS.has(n.tagName)) doAttrs(n);
    }
  }

  function doTitle() {
    if (titleApplied === document.title) return;
    titleOrig = document.title;
    const out = lookup(titleOrig.trim(), 0);
    if (out != null) { titleApplied = out; document.title = out; }
  }

  function restore() {
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
    let n;
    while ((n = w.nextNode())) {
      if (n.nodeType === 3) {
        if (textApplied.get(n) === n.data && textOrig.has(n)) n.data = textOrig.get(n);
        textApplied.delete(n);
      } else {
        const st = attrOrig.get(n);
        if (st) for (const a in st) if (n.getAttribute(a) === st[a][1]) n.setAttribute(a, st[a][0]);
        attrOrig.delete(n);
      }
    }
    if (titleApplied === document.title) document.title = titleOrig;
    titleApplied = null;
  }

  function watch() {
    if (observer) return;
    observer = new MutationObserver(recs => {
      for (const r of recs) {
        if (r.type === "childList") r.addedNodes.forEach(walk);
        else if (r.type === "characterData") doText(r.target);
        else if (r.type === "attributes") doAttrs(r.target);
      }
    });
    observer.observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
  }

  function paintToggle() {
    document.querySelectorAll("[data-lang-btn]").forEach(b => {
      const on = b.getAttribute("data-lang-btn") === lang;
      b.classList.toggle("active", on);
      b.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }

  function apply() {
    document.documentElement.lang = lang;
    if (lang === "kn") { walk(document.body); doTitle(); watch(); }
    else { if (observer) { observer.disconnect(); observer = null; } restore(); }
    paintToggle();
  }

  function setLang(l) {
    lang = l === "kn" ? "kn" : "en";
    try { localStorage.setItem(KEY, lang); } catch (e) { /* ignore */ }
    apply();
    document.dispatchEvent(new CustomEvent("sfa:lang", { detail: lang }));   // pages redraw charts, dates
  }

  window.SFA_I18N = {
    tr, setLang, get lang() { return lang; },
    locale: () => (lang === "kn" ? "kn-IN" : "en-IN"),
    months: () => (lang === "kn" ? KN.months : ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
  };

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-lang-btn]").forEach(b =>
      b.addEventListener("click", () => setLang(b.getAttribute("data-lang-btn"))));
    apply();
  });
})();
