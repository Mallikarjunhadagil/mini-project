/* Shared helpers for all pages */

async function api(url, options = {}) {
  let res;
  try {
    res = await fetch(url, options);
  } catch (e) {
    throw new Error("Could not reach the server. Check your connection.");
  }
  let data = null;
  try { data = await res.json(); } catch (e) { /* not json */ }
  if (res.status === 401) {
    window.location = "/login?next=" + encodeURIComponent(location.pathname);
    throw new Error("Please log in.");
  }
  if (!res.ok) throw new Error((data && data.error) || `Request failed (${res.status})`);
  return data;
}

function toast(message, type = "success") {
  const wrap = document.getElementById("toast-wrap");
  const el = document.createElement("div");
  el.className = `toast align-items-center text-bg-${type} border-0 show`;
  el.innerHTML = `<div class="d-flex"><div class="toast-body">${escapeHtml(message)}</div>
    <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button></div>`;
  wrap.appendChild(el);
  setTimeout(() => el.remove(), 4500);
}

function escapeHtml(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

const inr = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });
const fmtINR = n => inr.format(n || 0);

function setHTML(id, html) { const el = document.getElementById(id); if (el) el.innerHTML = html; }

function loadingHTML(text = "Loading...") {
  return `<div class="loading"><div class="spinner-border spinner-green" role="status"></div><span>${escapeHtml(text)}</span></div>`;
}

function errorHTML(message) {
  return `<div class="alert-sfa danger"><i class="bi bi-exclamation-triangle-fill"></i><div>${escapeHtml(message)}</div></div>`;
}

function modeBanner(mode, text) {
  const icon = mode === "demo" ? "bi-info-circle-fill" : "bi-check-circle-fill";
  return `<div class="mode-banner ${mode}"><i class="bi ${icon}"></i><div>${text}</div></div>`;
}

/* ---- saved location (shared between dashboard, weather and crop pages) ---- */
const LOC_KEY = "sfa_location";
const getSavedLocation = () => { try { return JSON.parse(localStorage.getItem(LOC_KEY)); } catch (e) { return null; } };
const saveLocation = loc => { try { localStorage.setItem(LOC_KEY, JSON.stringify(loc)); } catch (e) { /* ignore */ } };

/* GPS is only requested when the user clicks a button. */
function requestGPS() {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) { reject(new Error("This browser does not support GPS location.")); return; }
    navigator.geolocation.getCurrentPosition(
      pos => resolve({ lat: pos.coords.latitude, lon: pos.coords.longitude }),
      e => {
        const msg = e.code === 1
          ? "Location permission was denied. You can type your village or city instead."
          : "Could not get your location. You can type your village or city instead.";
        reject(new Error(msg));
      },
      { enableHighAccuracy: false, timeout: 12000, maximumAge: 300000 }
    );
  });
}

async function fetchWeather({ lat, lon, q }) {
  const params = q ? `q=${encodeURIComponent(q)}` : `lat=${lat}&lon=${lon}`;
  return api(`/api/weather?${params}`);
}

/* Weather icons: built-in icon font, so they work offline. The server sends OpenWeatherMap-style codes (e.g. "10d"). */
const WX_ICONS = { "01": "bi-sun", "02": "bi-cloud-sun", "03": "bi-cloud", "04": "bi-clouds", "09": "bi-cloud-drizzle",
                   "10": "bi-cloud-rain", "11": "bi-cloud-lightning-rain", "13": "bi-snow", "50": "bi-cloud-fog2" };
const wxClass = code => WX_ICONS[String(code).slice(0, 2)] || "bi-cloud";
const wxIcon = code => `<i class="bi ${WX_ICONS[String(code).slice(0, 2)] || "bi-cloud"}" aria-hidden="true"></i>`;

/* Chart colours. Fixed slots, so a category keeps its colour even when others are empty.
   These eight hues pass the colour-blind separation check for adjacent series. */
const CHART_COLORS = { blue: "#2a78d6", orange: "#eb6834", aqua: "#1baf7a", yellow: "#eda100",
                       magenta: "#e87ba4", green: "#008300", violet: "#6250d6", red: "#e34948", brand: "#2a8a42" };
if (window.Chart) {
  Chart.defaults.color = "#b4bfb5";
  Chart.defaults.font.family = '"Segoe UI", system-ui, -apple-system, Roboto, sans-serif';
  Chart.defaults.borderColor = "rgba(255,255,255,.1)";
}
const LOC = () => (window.SFA_I18N ? SFA_I18N.locale() : "en-IN");
const tr = s => (window.SFA_I18N ? SFA_I18N.tr(s) : s);
const fmtDay = iso => new Date(iso + "T00:00:00").toLocaleDateString(LOC(), { weekday: "short", day: "numeric", month: "short" });
const fmtTime = d => new Date(d).toLocaleTimeString(LOC());
const fmtDateTime = d => new Date(d).toLocaleString(LOC());
/* run fn again when the language is switched (redraws charts, dates, generated text) */
const onLang = fn => document.addEventListener("sfa:lang", fn);

function alertsHTML(alerts) {
  const icons = { danger: "bi-exclamation-octagon-fill", warning: "bi-exclamation-triangle-fill", success: "bi-check-circle-fill" };
  return alerts.map(a => `<div class="alert-sfa ${a.level}"><i class="bi ${icons[a.level] || icons.warning}"></i>
    <div><strong>${escapeHtml(a.title)}</strong><br>${escapeHtml(a.text)}</div></div>`).join("");
}

/* sidebar toggle on mobile */
document.addEventListener("DOMContentLoaded", () => {
  const sb = document.getElementById("sidebar"), scrim = document.getElementById("scrim"), btn = document.getElementById("menuBtn");
  const toggle = open => { sb.classList.toggle("open", open); scrim.classList.toggle("show", open); };
  if (btn) btn.addEventListener("click", () => toggle(!sb.classList.contains("open")));
  if (scrim) scrim.addEventListener("click", () => toggle(false));
});


/* ---- cinema shell: nav background on scroll, dropdown menus, row arrows ---- */
(function () {
  const nav = document.getElementById("cineNav");
  if (nav) { const f = () => nav.classList.toggle("scrolled", window.scrollY > 24); f(); window.addEventListener("scroll", f, { passive: true }); }
  const dds = document.querySelectorAll(".cine-dd");
  const closeAll = except => dds.forEach(d => { if (d !== except) { d.classList.remove("open"); const b = d.querySelector("button"); if (b) b.setAttribute("aria-expanded", "false"); } });
  dds.forEach(d => {
    const b = d.querySelector("button");
    b.addEventListener("click", e => { e.stopPropagation(); const open = !d.classList.contains("open"); closeAll(d); d.classList.toggle("open", open); b.setAttribute("aria-expanded", String(open)); });
    if (window.matchMedia("(hover: hover) and (min-width: 1360px)").matches && !d.classList.contains("cine-user")) {
      d.addEventListener("mouseenter", () => { closeAll(d); d.classList.add("open"); b.setAttribute("aria-expanded", "true"); });
      d.addEventListener("mouseleave", () => { d.classList.remove("open"); b.setAttribute("aria-expanded", "false"); });
    }
  });
  document.addEventListener("click", () => closeAll(null));
  document.addEventListener("keydown", e => { if (e.key === "Escape") closeAll(null); });
  document.querySelectorAll(".rail-wrap").forEach(w => {
    const t = w.querySelector(".rail-track");
    w.querySelectorAll(".rail-arrow").forEach(a => a.addEventListener("click", () => t.scrollBy({ left: (a.classList.contains("next") ? 1 : -1) * t.clientWidth * 0.85, behavior: "smooth" })));
  });
})();
