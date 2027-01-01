"use strict";
const $ = id => document.getElementById(id);
const form = $("filters"), PAGE = 30;
let data = {listings: [], risks: {}, sources: [], missing: []}, shown = PAGE;
const LANGS = {en: "en-GB", de: "de-DE", es: "es-ES"};
let lang = "en";
// Texts are looked up by their English wording; {x} marks a value to fill in.
const t = (en, values = {}) => (data.texts?.[en]?.[lang] ?? en).replace(/\{(\w+)\}/g, (m, k) => values[k] ?? m);
const names = Object.fromEntries([...form.elements.country].map(i => [i.value, i.parentElement.textContent.trim()]));
const num = (v, digits = 0) => new Intl.NumberFormat(LANGS[lang], {maximumFractionDigits: digits}).format(v);
const money = (v, c = "EUR") => new Intl.NumberFormat(LANGS[lang], {style: "currency", currency: c, maximumFractionDigits: 0}).format(v);
const day = d => new Date(d).toLocaleDateString(LANGS[lang], {dateStyle: "long", timeZone: "UTC"});
const isle = city => data.islands?.includes(city);
const hundreds = v => Math.round(v / 100) * 100;

// Listing text comes from other websites: it is only ever set as text.
function el(tag, text, cls) {
  const e = document.createElement(tag);
  if (text != null) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}

function tag(x) {
  const v = {p: Math.round(Math.abs(x.discount ?? 0) * 100),
    of: t(!x.zone ? (isle(x.city) ? "median of {n} on the island" : "median of {n} in the city") : /^\d/.test(x.zone) ? "median of {n} in postcode {z}" : "median of {n} in {z}", {n: x.comparables, z: x.zone})};
  if (x.rating === "good") return el("span", t("Good price: {p}% below {of}", v), "tag good");
  if (x.rating === "reason") return el("span", t("Cheap for a reason: {p}% below {of}", v), "tag suspicious");
  if (x.rating === "suspicious") return el("span", t("Suspiciously cheap: {p}% below {of}", v), "tag suspicious");
  if (x.rating === "normal") return el("span", t(x.discount >= 0 ? "{p}% below {of}" : "{p}% above {of}", v), "tag");
  if (x.rating === "elsewhere") return el("span", t("Not rated: may lie elsewhere"), "tag");
  return el("span", t(x.rating === "overview" ? "Portal results page" : "Not rated: too little data"), "tag");
}

// The public page carries no ad titles, so one is written from the facts.
function title(x) {
  if (x.title) return x.title;
  const house = x.type === "house", c = x.city;
  if (x.rating === "overview") return t(house ? "Results page: houses in {c}" : "Results page: flats in {c}", {c});
  const where = [x.place, x.code].filter(Boolean).join(" ");
  if (x.rating !== "elsewhere") return t(house ? "House in {p}" : "Flat in {p}", {p: x.place ? where : [c, x.code].filter(Boolean).join(" ")});
  if (!where) return t(house ? "House, {c} or nearby" : "Flat, {c} or nearby", {c});
  return t(house ? "House, outside {c} or place unclear: {p}" : "Flat, outside {c} or place unclear: {p}", {c, p: where});
}

function about(x) {
  return [x.features.length && t("The ad mentions: {f}.", {f: x.features.map(f => t(f)).join(", ")}),
    x.year && t("Built around {y}.", {y: x.year})].filter(Boolean).join(" ");
}

function card(x) {
  const li = el("li"), h = el("h3"), a = el("a", title(x));
  a.href = x.url; a.target = "_blank"; a.rel = "noopener noreferrer";
  h.append(a);
  li.append(h);
  if (x.price) {
    const p = el("div", x.price_eur ? money(x.price_eur) : money(x.price, x.currency), "price");
    li.append(p);
    if (x.price_eur && x.currency !== "EUR") li.append(el("p", t("Asking {v}", {v: money(x.price, x.currency)}), "meta"));
  }
  li.append(el("p", [`${x.city}, ${t(names[x.country])}`, x.area && `${num(x.area)} m²`,
    x.eur_m2 && `${money(x.eur_m2)}/m²`, x.rooms && t("{n} rooms", {n: x.rooms}), x.estrato && `Estrato ${x.estrato}`].filter(Boolean).join(" · "), "meta"), tag(x));
  if (x.country === "CO" && !x.estrato && ["good", "suspicious"].includes(x.rating))
    li.append(el("p", t("Estrato unknown: the low price may only reflect the area."), "meta"));
  if (about(x)) li.append(el("p", about(x), "about"));
  if (x.total_eur) li.append(el("p", t("With purchase costs: about {a} to {b}", {a: money(hundreds(x.total_eur[0])), b: money(hundreds(x.total_eur[1]))}), "meta"));
  if (x.url.includes("#offer-")) li.append(el("p", t("The link opens a results page. Look for this price and size there."), "meta"));
  if (x.risks.length) {
    const ul = el("ul", null, "risks");
    x.risks.forEach(r => ul.append(el("li", t(data.risks[r] || r))));
    li.append(ul);
  }
  const foot = el("div", null, "foot"), g = el("a", t("Rules: {c}", {c: t(names[x.country])}));
  g.href = `#guide-${x.country}`;
  const at = data.scanned?.[`${x.country}/${x.city}`];
  foot.append(el("span", [new URL(x.url).hostname.replace(/^www\./, ""), at && t("Checked {date}", {date: day(at * 1000)})].filter(Boolean).join(" · "), "meta"), g);
  li.append(foot);
  return li;
}

const doubtful = x => x.rating === "suspicious" || x.rating === "reason";
const SORT = {
  // Suspicious prices go last, so the "best" results are not the likeliest scams.
  discount: (a, b) => doubtful(a) - doubtful(b) || (b.discount ?? -9) - (a.discount ?? -9),
  price: (a, b) => (a.price_eur ?? Infinity) - (b.price_eur ?? Infinity) || 0,
  m2: (a, b) => (a.eur_m2 ?? 1e12) - (b.eur_m2 ?? 1e12),
  new: (a, b) => b.first_seen - a.first_seen,
};
const chosen = () => [...form.elements.country].filter(i => i.checked).map(i => i.value);

// Offers the places of the chosen countries that have results, islands on their own.
function places() {
  const pick = form.elements.place, old = pick.value, groups = new Map();
  for (const x of data.listings) {
    const key = `${x.country} ${isle(x.city) ? 1 : 0}`;
    if (!groups.has(key)) groups.set(key, new Set());
    groups.get(key).add(x.city);
  }
  pick.replaceChildren(pick.options[0], ...chosen().flatMap(c => [0, 1].filter(i => groups.has(`${c} ${i}`)).map(i => {
    const g = el("optgroup"), name = t(names[c]);
    g.label = i ? t("Islands, {c}", {c: name}) : name;
    g.append(...[...groups.get(`${c} ${i}`)].sort((a, b) => a.localeCompare(b)).map(city => {
      const o = el("option", city);
      o.value = `${c}/${city}`;
      return o;
    }));
    return g;
  })));
  pick.value = [...pick.options].some(o => o.value === old) ? old : "";
}

function render() {
  const f = form.elements, on = chosen(), max = Number(f.max.value) || Infinity, show = f.show.value;
  const list = data.listings.filter(x => on.includes(x.country) && (!f.type.value || x.type === f.type.value) &&
    (!f.place.value || f.place.value === `${x.country}/${x.city}`) &&
    (show === "leads" ? !x.price : x.price && (x.price_eur == null || x.price_eur <= max)) &&
    (show !== "good" || x.rating === "good") && (show !== "clean" || !x.risks.length)).sort(SORT[f.sort.value]);
  $("results").replaceChildren(...list.slice(0, shown).map(card));
  $("more").hidden = list.length <= shown;
  if (!data.status?.running) {
    $("status").textContent = data.listings.length
      ? t("{a} of {b} results match your filters.", {a: num(list.length), b: num(data.listings.length)})
      : data.sources.length ? t("Nothing scanned yet. Press “Scan now”.")
      : t("No source is configured yet. Set TAVILY_API_KEY or BRAVE_API_KEY and restart; the README shows how. The buying guide below works without it.");
  }
}

function errors(list) { $("errors").replaceChildren(...(list || []).map(e => el("li", e))); }

const fixed = [...document.querySelectorAll("[data-t]")].map(e => [e, e.textContent]);
function setLang(code) {
  lang = code;
  document.documentElement.lang = code;
  const values = e => ({a: e.dataset.a && num(e.dataset.a, 1), b: e.dataset.b && num(e.dataset.b, 1), date: e.dataset.date && day(e.dataset.date)});
  fixed.forEach(([e, en]) => { e.textContent = t(en, values(e)); });
  $("updated").textContent = data.updated ? t("Last scan: {date}", {date: day(data.updated * 1000)}) : "";
  document.querySelectorAll("#langs button").forEach(b => b.setAttribute("aria-pressed", b.value === code));
  places();
  render();
}
$("langs").addEventListener("click", e => {
  if (!e.target.value) return;
  setLang(e.target.value);
  try { localStorage.setItem("lang", lang); } catch { /* storage blocked: the choice lasts for this visit */ }
});
function firstLang() {
  let saved;
  try { saved = localStorage.getItem("lang"); } catch { /* storage blocked */ }
  return [saved, ...navigator.languages.map(l => l.slice(0, 2))].find(l => LANGS[l]) || "en";
}

async function load() {
  data = window.SNAPSHOT || await (await fetch("/api/data")).json();
  if (window.SNAPSHOT) $("scan").hidden = true;
  // The public page leaves out empty fields.
  data.listings = data.listings.map(x => ({risks: [], features: [], ...x}));
  errors(data.status.errors);
  setLang(lang);
  if (data.status.running) poll();
}

async function poll() {
  $("scan").disabled = true;
  try {
    const s = await (await fetch("/api/status")).json();
    errors(s.errors);
    if (s.running) {
      $("status").textContent = t("Scanning: {a} of {b} searches, {c} results so far.", {a: s.done, b: s.total, c: s.found});
      return setTimeout(poll, 1500);
    }
    $("scan").disabled = false;
    await load();
  } catch {
    $("scan").disabled = false;
    errors([t("The scanner is not responding. Is the Python program still running?")]);
  }
}

form.addEventListener("input", e => { shown = PAGE; if (e.target.name === "country") places(); render(); });
$("more").addEventListener("click", () => { shown += PAGE; render(); });
form.addEventListener("submit", async e => {
  e.preventDefault();
  if (!chosen().length) return errors([t("Choose at least one country.")]);
  const r = await fetch("/api/scan", {method: "POST", headers: {"Content-Type": "application/json", "X-Inmoscan": "1"},
    body: JSON.stringify({countries: chosen(), max_eur: form.elements.max.value})});
  if (r.ok) poll(); else errors([(await r.json()).error]);
});
function openGuide() {
  const d = location.hash.startsWith("#guide-") && $(location.hash.slice(1));
  if (d) { d.open = true; d.scrollIntoView(); }
}
addEventListener("hashchange", openGuide);
lang = firstLang();
load().then(openGuide).catch(() => errors([t("Could not load the listings.")]));
