/* Farm Connect page behaviour: menu, confirm boxes, gallery, filters and messaging. No framework needed. */
(function () {
  "use strict";
  const $ = (s, r) => (r || document).querySelector(s);
  const T = s => (window.SFA_I18N ? window.SFA_I18N.tr(s) : s);

  // mobile menu
  const burger = $("#fcBurger"), nav = $("#fcNav");
  if (burger && nav) burger.addEventListener("click", () => {
    const open = nav.classList.toggle("open");
    burger.setAttribute("aria-expanded", open ? "true" : "false");
  });

  // "are you sure?" on forms that carry data-confirm
  document.addEventListener("submit", e => {
    const msg = e.target.getAttribute && e.target.getAttribute("data-confirm");
    if (msg && !window.confirm(T(msg))) e.preventDefault();
  });

  // product photo gallery
  const big = $("#galleryImg");
  document.querySelectorAll(".fc-thumbs button[data-src]").forEach(b => b.addEventListener("click", () => {
    if (big) big.src = b.getAttribute("data-src");
    document.querySelectorAll(".fc-thumbs button").forEach(x => x.classList.toggle("on", x === b));
  }));

  // marketplace: extra filters on phones
  const ft = $("#filterToggle"), fx = $("#filterExtra");
  if (ft && fx) ft.addEventListener("click", () => {
    const on = fx.classList.toggle("show");
    ft.setAttribute("aria-expanded", on ? "true" : "false");
  });

  // unread badges
  function setDot(id, n) {
    let el = document.getElementById(id);
    if (!el) return;
    el.textContent = n; el.hidden = !n;
  }
  function refreshCounts() {
    if (!window.FC || !window.FC.signedIn) return;
    fetch("/farmconnect/api/unread", { credentials: "same-origin" }).then(r => r.ok ? r.json() : null).then(d => {
      if (d) { setDot("msgDot", d.unread_messages); setDot("notifDot", d.unread_notifications); }
    }).catch(() => {});
  }

  // ---------------------------------------------------------------- chat
  const chat = $("#fcChat"), box = $("#fcMsgs");
  let socket = null;
  if (window.FC && window.FC.signedIn && window.FC.realtime && window.io) {
    try { socket = window.io(); } catch (e) { socket = null; }
  }
  if (chat && box && chat.dataset.cid) {
    const cid = chat.dataset.cid;
    let last = 0;
    const seen = new Set();
    const fmtTime = iso => {
      const d = new Date(iso);
      if (isNaN(d)) return "";
      const loc = window.SFA_I18N ? window.SFA_I18N.locale() : "en-IN";
      return d.toLocaleString(loc, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
    };
    function paint(m) {
      if (seen.has(m.id)) return;
      seen.add(m.id); last = Math.max(last, m.id);
      const el = document.createElement("div");
      el.className = "fc-msg" + (m.system ? " system" : m.mine ? " mine" : "") + (m.kind === "offer" ? " offer" : "");
      el.dataset.id = m.id;
      if (!m.system && !m.mine) { const w = document.createElement("div"); w.className = "who"; w.textContent = m.sender; el.appendChild(w); }
      if (m.kind === "offer") {
        const a = document.createElement("div"); a.className = "offer-amt";
        a.textContent = "Rs " + m.price + "/kg" + (m.quantity ? " for " + m.quantity + " kg" : "");
        el.appendChild(a);
      }
      const b = document.createElement("div"); b.textContent = m.body; el.appendChild(b);   // textContent: never HTML
      if (!m.system) { const t = document.createElement("time"); t.textContent = fmtTime(m.at); el.appendChild(t); }
      box.appendChild(el);
    }
    function scroll() { box.scrollTop = box.scrollHeight; }
    try { JSON.parse($("#fcInitial").textContent).forEach(paint); } catch (e) { /* empty thread */ }
    scroll();

    function poll() {
      fetch("/farmconnect/api/messages/" + cid + "?after=" + last, { credentials: "same-origin" })
        .then(r => r.ok ? r.json() : null).then(d => {
          if (!d || !d.messages.length) return;
          const atEnd = box.scrollHeight - box.scrollTop - box.clientHeight < 80;
          d.messages.forEach(paint);
          if (atEnd) scroll();
          refreshCounts();
        }).catch(() => {});
    }
    setInterval(() => { if (!document.hidden) poll(); }, socket ? 15000 : 3000);
    document.addEventListener("visibilitychange", () => { if (!document.hidden) poll(); });
    if (socket) socket.on("message", p => { if (String(p.conversation_id) === String(cid)) poll(); });

    const form = $("#fcSend"), text = $("#fcText");
    form.addEventListener("submit", e => {
      e.preventDefault();
      const price = $("#offPrice").value.trim(), qty = $("#offQty").value.trim();
      const body = text.value.trim();
      const offer = !!price;
      if (!offer && !body) return;
      const btn = form.querySelector("button[type=submit]");
      btn.disabled = true;
      fetch("/farmconnect/api/messages/" + cid, {
        method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ kind: offer ? "offer" : "text", body, price, quantity: qty })
      }).then(r => r.json().then(d => ({ ok: r.ok, d }))).then(({ ok, d }) => {
        if (!ok) { window.toast ? window.toast(T(d.error || "Could not send."), "danger") : alert(d.error); return; }
        paint(d.message); scroll();
        text.value = ""; $("#offPrice").value = ""; $("#offQty").value = "";
        const ob = $("#offerBox"); if (ob && ob.classList.contains("show") && window.bootstrap) window.bootstrap.Collapse.getOrCreateInstance(ob).hide();
      }).catch(() => { window.toast ? window.toast(T("Could not send. Check your connection."), "danger") : alert("Could not send."); })
        .finally(() => { btn.disabled = false; text.focus(); });
    });
  } else {
    setInterval(() => { if (!document.hidden) refreshCounts(); }, 30000);
    if (socket) socket.on("notification", refreshCounts);
    if (socket) socket.on("message", refreshCounts);
  }
})();
