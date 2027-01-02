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
// Like Map.groupBy, which older browsers lack.
function groupBy(list, key) {
  const m = new Map();
  for (const x of list) m.get(key(x))?.push(x) ?? m.set(key(x), [x]);
  return m;
}
const day = d => new Date(d).toLocaleDateString(LANGS[lang], {dateStyle: "long", timeZone: "UTC"});
const region = x => data.regions?.[`${x.country}/${x.city}`] || x.city;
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

// What the home could earn when let by the month: the area's average rent per m² times its size.
// Large homes earn less per m², so what exceeds 100 m² counts half (a rule of thumb).
// No estimate where the offer is not the whole home, free to let, at a real price and in that place.
const NO_RENT = ["bare_ownership", "occupied", "leasehold", "possession_only", "auction", "share"];
const HIGH_YIELD = 0.12;
function rent(x) {
  const key = `${x.country}/${x.city}`;
  const r = data.rents?.[`${key}/${(x.place || "").split(",")[0].trim().toLowerCase()}`] || data.rents?.[key];
  if (!r || !x.area || !x.price_eur || ["overview", "elsewhere", "suspicious"].includes(x.rating) || x.risks.some(k => NO_RENT.includes(k))) return null;
  const month = r.m2 * (Math.min(x.area, 100) + Math.max(x.area - 100, 0) / 2);
  return {month, of: r.of, url: r.url, year: needsWork(x) ? null : month * 12 / x.price_eur};
}
function rentLines(x) {
  const r = rent(x);
  if (!r) return [];
  const p = el("p", t(r.year ? "Estimated rent: about {r} a month · {y}% a year before costs" : "Estimated rent once renovated: about {r} a month",
    {r: money(Math.round(r.month / 10) * 10), y: num((r.year || 0) * 100, 1)}), "rent");
  const from = el("p", null, "meta"), a = el("a", t("average rent: {p}", {p: r.of}));
  a.href = r.url; a.target = "_blank"; a.rel = "noopener noreferrer";
  from.append(a);
  if (r.year > HIGH_YIELD) from.append(" · " + t("Unusually high: the home or its area probably rents below average."));
  return [p, from];
}

// Offers the visitor has hidden, kept in this browser. The key has no address, as the
// same offer turns up under another one after the next scan.
const idOf = x => x.price ? [x.country, x.city, x.type, Math.round(x.price), Math.round(x.area || 0)].join("|") : x.url;
let hidden = new Set();
function loadHidden() {
  try { hidden = new Set(JSON.parse(localStorage.getItem("hidden") || "[]")); } catch { /* storage blocked or unreadable: start empty */ }
}
loadHidden();
function toggleHidden(id) {
  loadHidden();  // another tab may have changed it
  if (!hidden.delete(id)) hidden.add(id);
  try { localStorage.setItem("hidden", JSON.stringify([...hidden])); } catch { /* storage blocked: lasts for this visit */ }
}

const direct = x => x.rating !== "overview" && !x.url.includes("#offer-");
// Fincaraíz numbers its ads in order and answers withdrawn ones with a result list.
const adNumber = x => Number(x.url.match(/fincaraiz\.com\.co\/[\w-]+-en-venta[\w-]*\/(\d+)$/)?.[1]) || null;
let newest = 0;
const OLD = 2e6;  // this far behind the newest ad; a guess, as ads carry no date
const old = x => adNumber(x) && adNumber(x) < newest - OLD;

// Ads rarely state a date. What we know: the day a scan first saw the offer, and the
// number of the ad, which grows over time within its portal. Numbers of different
// portals cannot be compared, so each ad gets its rank among those of its portal.
const SERIES = [/(zonaprop)\.com\.ar\/propiedades\/.*-(\d+)\.html$/, /(argenprop)\.com\/[\w-]+--(\d+)$/,
  /(fincaraiz)\.com\.co\/[\w-]+-en-venta[\w-]*\/(\d+)$/, /(kleinanzeigen)\.de\/s-anzeige\/[^/]+\/(\d+)/,
  /(idealista)\.com\/(?:\w\w\/)?inmueble\/(\d+)/, /(yaencontre)\.com\/.*\/inmueble-\d+-(\d+)/];
function rankAds() {
  const series = new Map();
  for (const x of data.listings) {
    x.rank = -1;
    const m = SERIES.map(r => x.url.match(r)).find(Boolean);
    if (!m) continue;
    if (!series.has(m[1])) series.set(m[1], []);
    series.get(m[1]).push([Number(m[2]), x]);
  }
  for (const list of series.values()) list.sort((a, b) => a[0] - b[0]).forEach(([, x], i) => { x.rank = (i + 1) / list.length; });
}
const seen = x => x.seen ?? Math.floor(x.first_seen / 86400);

// A web search for the same offer, for links that no longer work.
function searchLink(x) {
  const house = x.type === "house";
  const word = x.country === "DE" ? (house ? "Haus kaufen" : "Wohnung kaufen") : `${house ? "casa" : x.country === "ES" ? "piso" : x.country === "AR" || x.country === "PY" ? "departamento" : "apartamento"} en venta`;
  const price = x.price && new Intl.NumberFormat("de-DE", {maximumFractionDigits: 0}).format(x.price);
  const place = x.place?.includes(x.city) ? x.place : [x.place, x.city].filter(Boolean).join(" ");
  const q = [word, place, x.code, x.area && `${Math.round(x.area)} m²`, price, new URL(x.url).hostname.replace(/^www\./, "")].filter(Boolean).join(" ");
  return `https://duckduckgo.com/?q=${encodeURIComponent(q)}`;
}

function card(x) {
  const li = el("li"), h = el("h3"), a = el("a", title(x));
  a.href = x.url.replace(/#offer-.*/, ""); a.target = "_blank"; a.rel = "noopener noreferrer";
  h.append(a);
  li.append(h);
  if (needsWork(x)) li.append(el("p", t("Needs renovation") + (x.country === "DE" && lang !== "de" ? " (sanierungsbedürftig)" : ""), "work"));
  if (x.price) {
    const p = el("div", x.price_eur ? money(x.price_eur) : money(x.price, x.currency), "price");
    li.append(p);
    if (x.price_eur && x.currency !== "EUR") li.append(el("p", t("Asking {v}", {v: money(x.price, x.currency)}), "meta"));
  }
  li.append(el("p", [[...new Set([x.city, region(x), t(names[x.country])])].join(", "), x.area && `${num(x.area)} m²`,
    x.eur_m2 && `${money(x.eur_m2)}/m²`, x.rooms && t("{n} rooms", {n: x.rooms}), x.estrato && t(x.estrato_likely ? "probably estrato {n}" : "estrato {n}", {n: x.estrato})].filter(Boolean).join(" · "), "meta"), tag(x));
  if (x.country === "CO" && !x.estrato) li.append(el("p", t("The district is mostly estrato 4 to 6. Ask for the estrato of this home."), "meta"));
  if (about(x)) li.append(el("p", about(x), "about"));
  if (x.total_eur) li.append(el("p", t("With purchase costs: about {a} to {b}", {a: money(hundreds(x.total_eur[0])), b: money(hundreds(x.total_eur[1]))}), "meta"));
  li.append(...rentLines(x));
  const go = el("a", t(direct(x) ? "Open the ad" : "Open the portal's list"), "go");
  go.href = a.href; go.target = "_blank"; go.rel = "noopener noreferrer";
  li.append(go);
  if (x.url.includes("#offer-")) li.append(el("p", t("No direct link: look for this price and size in the list."), "meta"));
  if (old(x)) li.append(el("p", t("Old ad: it may be withdrawn, and the portal may then show a list."), "meta"));
  const again = el("a", t("Link not working? Search for this offer"));
  again.href = searchLink(x); again.target = "_blank"; again.rel = "noopener noreferrer";
  const line = el("p", null, "meta");
  line.append(again);
  li.append(line);
  if (x.risks.length) {
    const ul = el("ul", null, "risks");
    x.risks.forEach(r => ul.append(el("li", t(data.risks[r] || r))));
    li.append(ul);
  }
  const foot = el("div", null, "foot"), g = el("a", t("Rules: {c}", {c: t(names[x.country])}));
  g.href = `#guide-${x.country}`;
  const at = data.scanned?.[`${x.country}/${x.city}`];
  foot.append(el("span", [new URL(x.url).hostname.replace(/^www\./, ""), at && t("Checked {date}", {date: day(at * 1000)}), seen(x) && t("first seen {date}", {date: day(seen(x) * 864e5)})].filter(Boolean).join(" · "), "meta"), g);
  li.append(foot);
  const gone = hidden.has(idOf(x)), b = el("button", t(gone ? "Show again" : "Hide"), "hide");
  b.type = "button"; b.dataset.id = idOf(x);
  b.setAttribute("aria-label", `${b.textContent}: ${a.textContent}`);
  li.append(b);
  return li;
}

// Districts on an official list of low-income areas. Their homes are cheap for that reason,
// so being cheaper than the rest of the city does not make a good price there.
const bare = s => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
function markLowIncome(x) {
  const names = data.low_income?.[`${x.country}/${x.city}`], where = names && ` ${bare(x.place || x.title || "").replace(/[^a-z]+/g, " ")} `;
  if (x.rating === "elsewhere" || !names?.some(n => where.includes(` ${n} `)) || x.risks.includes("low_income")) return x;
  return {...x, risks: [...x.risks, "low_income"], rating: x.rating === "good" && !x.zone ? "reason" : x.rating};
}
const poor = x => x.risks.includes("low_income");
const needsWork = x => x.risks.includes("renovation");
const doubtful = x => x.rating === "suspicious" || x.rating === "reason";
const yieldRank = x => { const y = rent(x)?.year ?? -1; return y > HIGH_YIELD ? HIGH_YIELD - y : y < 0 ? -99 : y; };
const SORT = {
  // Suspicious prices go last, so the "best" results are not the likeliest scams.
  discount: (a, b) => doubtful(a) - doubtful(b) || (b.discount ?? -9) - (a.discount ?? -9),
  price: (a, b) => (a.price_eur ?? Infinity) - (b.price_eur ?? Infinity) || 0,
  m2: (a, b) => (a.eur_m2 ?? 1e12) - (b.eur_m2 ?? 1e12),
  // Implausibly high estimates go after the plausible ones, offers without one last.
  yield: (a, b) => yieldRank(b) - yieldRank(a),
  new: (a, b) => seen(b) - seen(a) || b.rank - a.rank || SORT.discount(a, b),
};
const chosen = () => [...form.elements.country].filter(i => i.checked).map(i => i.value);

// Fills a select with one group per country or state and keeps the choice if it is still there.
function options(pick, groups) {
  const old = pick.value;
  pick.replaceChildren(pick.options[0], ...groups.map(([label, items]) => {
    const g = el("optgroup");
    g.label = label;
    g.append(...items.map(([value, text]) => {
      const o = el("option", text);
      o.value = value;
      return o;
    }));
    return g;
  }));
  pick.value = [...pick.options].some(o => o.value === old) ? old : "";
}

// The places that have results, in the order country, state, city.
let order = new Map();
function places() {
  const on = chosen(), seen = new Map();
  for (const x of data.listings) seen.set(`${x.country}/${x.city}`, x);
  const all = Object.keys(names).flatMap(c => [...seen.values()].filter(x => x.country === c)
    .sort((a, b) => region(a).localeCompare(region(b)) || a.city.localeCompare(b.city)));
  order = new Map(all.map((x, i) => [`${x.country}/${x.city}`, i]));
  const open = all.filter(x => on.includes(x.country));
  const by = (list, label) => [...groupBy(list, label)];
  options(form.elements.region, by(open, x => t(names[x.country])).map(([name, list]) =>
    [name, [...new Set(list.map(region))].map(r => [`${list[0].country}/${r}`, r])]));
  const only = form.elements.region.value;
  options(form.elements.place, by(open.filter(x => !only || only === `${x.country}/${region(x)}`), x => `${region(x)} · ${t(names[x.country])}`)
    .map(([name, list]) => [name, list.map(x => [`${x.country}/${x.city}`, x.city])]));
}

const FEW = 3, PLACES = 8;  // offers shown per place, and places per page, before "show"
// One block per place with its best offers, under the name of its state.
function grouped(list) {
  const groups = [...groupBy(list, x => `${x.country}/${x.city}`)].sort((a, b) => order.get(a[0]) - order.get(b[0]));
  let last;
  $("more").hidden = groups.length <= shown / PAGE * PLACES;
  return groups.slice(0, shown / PAGE * PLACES).flatMap(([key, offers]) => {
    const x = offers[0], state = `${region(x)}, ${t(names[x.country])}`, out = [];
    if (state !== last) out.push(heading("h2", state, "state"));
    last = state;
    const head = heading("h3", x.city, "city");
    head.append(el("span", t(offers.length === 1 ? "1 result" : "{n} results", {n: num(offers.length)}), "meta"));
    if (offers.length > FEW) {
      const b = el("button", t("Show all in {c}", {c: x.city}));
      b.type = "button"; b.value = key;
      head.append(b);
    }
    return [...out, head, ...offers.slice(0, FEW).map(card)];
  });
}
function heading(tag, text, cls) {
  const li = el("li", null, cls);
  li.append(el(tag, text));
  return li;
}

function render() {
  const f = form.elements, on = chosen(), min = Number(f.min.value) || 0, max = Number(f.max.value) || Infinity, maxCo = Number(f.maxco.value) || Infinity, show = f.show.value;
  const mine = show === "hidden";
  const found = data.listings.filter(x => on.includes(x.country) && mine === hidden.has(idOf(x)) && (!f.type.value || x.type === f.type.value) &&
    (!f.region.value || f.region.value === `${x.country}/${region(x)}`) &&
    (!f.place.value || f.place.value === `${x.country}/${x.city}`) &&
    (mine || (show === "leads" ? !x.price : x.price && (x.price_eur == null || (x.price_eur >= min && x.price_eur <= (x.country === "CO" ? maxCo : max))))) &&
    (show !== "good" || x.rating === "good"));
  const list = found.filter(x => mine || !(f.nosuspicious.checked && x.rating === "suspicious") && !(f.nowarnings.checked && x.risks.length) && !(f.nowork.checked && needsWork(x)) && !(f.nopoor.checked && poor(x)) && !(f.nolist.checked && !direct(x)) && !(f.noold.checked && old(x)))
    .sort(SORT[f.sort.value]);
  if (f.arrange.value || f.place.value || mine) {
    $("results").replaceChildren(...list.slice(0, shown).map(card));
    $("more").hidden = list.length <= shown;
  } else $("results").replaceChildren(...grouped(list));
  if (!data.status?.running) {
    $("status").textContent = data.listings.length
      ? t("{a} of {b} results match your filters.", {a: num(list.length), b: num(data.listings.length)}) + (found.length > list.length ? " " + t("Removed by your choices above: {n}.", {n: num(found.length - list.length)}) : "") + (hidden.size && !mine ? " " + t("Hidden by you: {n}.", {n: num(data.listings.filter(x => hidden.has(idOf(x))).length)}) : "")
      : data.sources.length ? t("Nothing scanned yet. Press “Scan now”.")
      : t("No source is configured yet. Set TAVILY_API_KEY or BRAVE_API_KEY and restart; the README shows how. The buying guide below works without it.");
  }
}
$("results").addEventListener("click", e => {
  if (e.target.matches("button.hide")) {
    const at = [...document.querySelectorAll("button.hide")].indexOf(e.target);
    toggleHidden(e.target.dataset.id);
    render();
    const left = document.querySelectorAll("button.hide");
    (left[Math.min(at, left.length - 1)] || form.elements.show).focus({preventScroll: true});
    return;
  }
  if (!e.target.matches("button[value]")) return;
  form.elements.place.value = e.target.value;
  shown = PAGE;
  render();
  form.elements.place.focus({preventScroll: true});
  $("status").scrollIntoView();
});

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
  data.listings = data.listings.map(x => ({risks: [], features: [], ...x})).map(markLowIncome);
  rankAds();
  newest = data.listings.reduce((m, x) => Math.max(m, adNumber(x) || 0), 0);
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

form.addEventListener("input", e => { shown = PAGE; if (["country", "region"].includes(e.target.name)) places(); render(); });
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
