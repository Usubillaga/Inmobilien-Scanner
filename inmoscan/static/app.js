"use strict";
const $ = id => document.getElementById(id);
const form = $("filters"), PAGE = 30;
let data = {listings: [], risks: {}, sources: [], missing: []}, shown = PAGE;
const names = Object.fromEntries([...form.elements.country].map(i => [i.value, i.parentElement.textContent.trim()]));
const money = (v, c = "EUR") => new Intl.NumberFormat("en-GB", {style: "currency", currency: c, maximumFractionDigits: 0}).format(v);
const hundreds = v => Math.round(v / 100) * 100;

// Listing text comes from other websites: it is only ever set as text.
function el(tag, text, cls) {
  const e = document.createElement(tag);
  if (text != null) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}

function tag(x) {
  const pct = Math.round(Math.abs(x.discount ?? 0) * 100), of = `median of ${x.comparables} in ${x.zone ? "postcode " + x.zone : "the city"}`;
  if (x.rating === "good") return el("span", `Good price: ${pct}% below ${of}`, "tag good");
  if (x.rating === "suspicious") return el("span", `Suspiciously cheap: ${pct}% below ${of}`, "tag suspicious");
  if (x.rating === "normal") return el("span", `${pct}% ${x.discount >= 0 ? "below" : "above"} ${of}`, "tag");
  if (x.rating === "elsewhere") return el("span", "Not rated: may be outside the city", "tag");
  return el("span", x.rating === "overview" ? "Portal results page" : "Not rated: too little data", "tag");
}

function card(x) {
  const li = el("li"), h = el("h3"), a = el("a", x.title);
  a.href = x.url; a.target = "_blank"; a.rel = "noopener noreferrer";
  h.append(a);
  li.append(h);
  if (x.price) {
    const p = el("div", x.price_eur ? money(x.price_eur) : money(x.price, x.currency), "price");
    li.append(p);
    if (x.price_eur && x.currency !== "EUR") li.append(el("p", `Asking ${money(x.price, x.currency)}`, "meta"));
  }
  li.append(el("p", [`${x.city}, ${names[x.country]}`, x.area && `${Math.round(x.area)} m²`,
    x.eur_m2 && `${money(x.eur_m2)}/m²`, x.rooms && `${x.rooms} room${x.rooms > 1 ? "s" : ""}`].filter(Boolean).join(" · "), "meta"), tag(x));
  if (x.total_eur) li.append(el("p", `With purchase costs: about ${money(hundreds(x.total_eur[0]))} to ${money(hundreds(x.total_eur[1]))}`, "meta"));
  if (x.url.includes("#offer-")) li.append(el("p", "The link opens a results page. Look for this price and size there.", "meta"));
  if (x.risks.length) {
    const ul = el("ul", null, "risks");
    x.risks.forEach(r => ul.append(el("li", data.risks[r] || r)));
    li.append(ul);
  }
  const foot = el("div", null, "foot"), g = el("a", `${names[x.country]} rules`);
  g.href = `#guide-${x.country}`;
  foot.append(el("span", new URL(x.url).hostname.replace(/^www\./, ""), "meta"), g);
  li.append(foot);
  return li;
}

const SORT = {
  // Suspicious prices go last, so the "best" results are not the likeliest scams.
  discount: (a, b) => (a.rating === "suspicious") - (b.rating === "suspicious") || (b.discount ?? -9) - (a.discount ?? -9),
  price: (a, b) => (a.price_eur ?? Infinity) - (b.price_eur ?? Infinity) || 0,
  m2: (a, b) => (a.eur_m2 ?? 1e12) - (b.eur_m2 ?? 1e12),
  new: (a, b) => b.first_seen - a.first_seen,
};
const chosen = () => [...form.elements.country].filter(i => i.checked).map(i => i.value);

function render() {
  const f = form.elements, on = chosen(), max = Number(f.max.value) || Infinity, show = f.show.value;
  const list = data.listings.filter(x => on.includes(x.country) && (!f.type.value || x.type === f.type.value) &&
    (show === "leads" ? !x.price : x.price && (x.price_eur == null || x.price_eur <= max)) &&
    (show !== "good" || x.rating === "good") && (show !== "clean" || !x.risks.length)).sort(SORT[f.sort.value]);
  $("results").replaceChildren(...list.slice(0, shown).map(card));
  $("more").hidden = list.length <= shown;
  if (!data.status?.running) {
    $("status").textContent = data.listings.length
      ? `${list.length} of ${data.listings.length} results match your filters.`
      : data.sources.length ? "Nothing scanned yet. Press “Scan now”."
      : "No source is configured yet. Set TAVILY_API_KEY or BRAVE_API_KEY and restart; the README shows how. The buying guide below works without it.";
  }
}

function errors(list) { $("errors").replaceChildren(...(list || []).map(e => el("li", e))); }

async function load() {
  data = window.SNAPSHOT || await (await fetch("/api/data")).json();
  if (window.SNAPSHOT) $("scan").hidden = true;
  errors(data.status.errors);
  render();
  if (data.status.running) poll();
}

async function poll() {
  $("scan").disabled = true;
  try {
    const s = await (await fetch("/api/status")).json();
    errors(s.errors);
    if (s.running) {
      $("status").textContent = `Scanning: ${s.done} of ${s.total} searches, ${s.found} results so far.`;
      return setTimeout(poll, 1500);
    }
    $("scan").disabled = false;
    await load();
  } catch {
    $("scan").disabled = false;
    errors(["The scanner is not responding. Is the Python program still running?"]);
  }
}

form.addEventListener("input", () => { shown = PAGE; render(); });
$("more").addEventListener("click", () => { shown += PAGE; render(); });
form.addEventListener("submit", async e => {
  e.preventDefault();
  if (!chosen().length) return errors(["Choose at least one country."]);
  const r = await fetch("/api/scan", {method: "POST", headers: {"Content-Type": "application/json", "X-Inmoscan": "1"},
    body: JSON.stringify({countries: chosen(), max_eur: form.elements.max.value})});
  if (r.ok) poll(); else errors([(await r.json()).error]);
});
function openGuide() {
  const d = location.hash.startsWith("#guide-") && $(location.hash.slice(1));
  if (d) { d.open = true; d.scrollIntoView(); }
}
addEventListener("hashchange", openGuide);
load().then(openGuide).catch(() => errors(["Could not load the listings."]));
