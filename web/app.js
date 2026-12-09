// Fresher feed page. feed.json is already cleaned, deduped and sorted by the
// Python pipeline (python -m jobfeed.export); this file only filters and renders.
"use strict";

const $ = (id) => document.getElementById(id);
const els = { q: $("q"), cities: $("cities"), count: $("count"), list: $("list"), empty: $("empty"), reset: $("reset") };

const state = { jobs: [], city: "", q: "" };

const dateFmt = new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short" });

const norm = (s) => (s || "").toLowerCase().replace(/\s+/g, " ").trim();

function matchesQuery(job, q) {
  return !q || norm(job.title).includes(q) || norm(job.company).includes(q);
}

// ---- URL state: ?city=Pune&q=analyst, same shape as the backend API, so a filtered view can be shared.
function readUrl() {
  const p = new URLSearchParams(location.search);
  state.city = p.get("city") || "";
  state.q = p.get("q") || "";
}

function writeUrl() {
  const p = new URLSearchParams();
  if (state.city) p.set("city", state.city);
  if (state.q.trim()) p.set("q", state.q.trim());
  const qs = p.toString();
  history.replaceState(null, "", qs ? `?${qs}` : location.pathname);
}

// ---- Rendering
function el(tag, props = {}, children = []) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children); // text via textContent/append only, never innerHTML, so data cannot inject markup
  return node;
}

function card(job) {
  const isIntern = /intern/i.test(job.experience);
  const posted = new Date(`${job.posted_on}T00:00:00`);
  return el("li", { className: "card" }, [
    el("h2", {}, [el("a", { href: job.url, target: "_blank", rel: "noopener noreferrer", textContent: job.title })]),
    el("p", { className: "company", textContent: job.company }),
    el("div", { className: "meta" }, [
      el("span", { className: isIntern ? "badge intern" : "badge", textContent: job.experience }),
      el("span", { className: "place", textContent: job.city }),
      el("time", { className: "date", dateTime: job.posted_on, textContent: isNaN(posted) ? job.posted_on : dateFmt.format(posted) }),
    ]),
  ]);
}

function renderCities(matchingQuery) {
  const counts = new Map();
  for (const j of matchingQuery) counts.set(j.city, (counts.get(j.city) || 0) + 1);
  // Every city stays listed (zero counts disabled). The selected one is pinned first so it is
  // never scrolled out of view on a phone; the rest go by count.
  const all = [...new Set(state.jobs.map((j) => j.city))].sort(
    (a, b) => (b === state.city) - (a === state.city) || (counts.get(b) || 0) - (counts.get(a) || 0) || a.localeCompare(b)
  );

  const chip = (value, label, n) => {
    const b = el("button", { type: "button", className: "chip" }, [label, el("span", { className: "n", textContent: n })]);
    b.dataset.city = value;
    b.setAttribute("aria-pressed", String(state.city === value));
    b.disabled = n === 0 && state.city !== value;
    return b;
  };

  els.cities.replaceChildren(
    chip("", "All cities", matchingQuery.length),
    ...all.map((c) => chip(c, c, counts.get(c) || 0))
  );
}

function render() {
  const q = norm(state.q);
  const matchingQuery = state.jobs.filter((j) => matchesQuery(j, q));
  const visible = state.city ? matchingQuery.filter((j) => j.city === state.city) : matchingQuery;

  renderCities(matchingQuery);
  els.list.replaceChildren(...visible.map(card));
  els.empty.hidden = visible.length > 0;

  const where = state.city ? ` in ${state.city}` : "";
  els.count.textContent = `${visible.length} fresher ${visible.length === 1 ? "opening" : "openings"}${where}`;
}

// ---- Events
els.q.addEventListener("input", () => { state.q = els.q.value; writeUrl(); render(); });

els.cities.addEventListener("click", (e) => {
  const b = e.target.closest(".chip");
  if (!b || b.disabled) return;
  state.city = b.dataset.city;
  writeUrl();
  render();
  b.scrollIntoView({ block: "nearest", inline: "nearest" });
});

els.reset.addEventListener("click", () => {
  state.city = ""; state.q = ""; els.q.value = "";
  writeUrl(); render(); els.q.focus();
});

// ---- Boot
async function init() {
  readUrl();
  els.q.value = state.q;
  try {
    const res = await fetch("feed.json", { cache: "no-cache" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    state.jobs = await res.json();
    // A ?city= that isn't in the feed (e.g. "bangalore") is matched case-insensitively, else dropped.
    if (state.city) {
      state.city = state.jobs.map((j) => j.city).find((c) => norm(c) === norm(state.city)) || "";
      writeUrl();
    }
    render();
  } catch (err) {
    els.count.textContent = "Couldn't load jobs. Check your connection and retry.";
    els.count.append(" ", el("button", { type: "button", textContent: "Retry", onclick: () => location.reload() }));
    console.error(err);
  }
}

init();
