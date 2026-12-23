// Searches the texts with Pagefind. The index is made by build.py and fetched in small parts.
const form = document.querySelector(".filter"), status = form.querySelector("[role=status]"), hits = document.querySelector(".hits");
const more = document.querySelector(".more"), variants = document.querySelector(".variants");
const words = JSON.parse(form.dataset.words), fields = ["q", "tid", "sprog", "orden"].map((n) => form.elements[n]);
const danish = document.documentElement.lang === "da", STEP = 10;
let pagefind, results = [], shown = 0, latest = 0;

const number = (n) => n.toLocaleString(danish ? "da-DK" : "en-GB");
const link = (url) => form.dataset.home + url.slice(url.lastIndexOf("brev/"));

function date(text) {
  if (!text) return words.undated;
  const [year, month, day] = text.split("-");
  return [day && +day + (danish ? "." : ""), month && words.months[month - 1], year].filter(Boolean).join(" ");
}

// The spelling of the time beside that of today: each difference alone, both ways, and all the older ones together
const OLDER = [["å", "aa"], ["kø", "kjø"], ["kæ", "kjæ"], ["gæ", "gjæ"], ["gø", "gjø"], ["ks", "x"], ["kv", "qv"], ["ej", "ei"], ["øj", "øi"]];
function spellings(text) {
  const lower = text.toLowerCase(), all = OLDER.flatMap(([a, b]) => [lower.replaceAll(a, b), lower.replaceAll(b, a)]);
  all.push(OLDER.reduce((t, [a, b]) => t.replaceAll(a, b), lower));
  return [...new Set(all)].filter((t) => t !== lower);
}

const fold = (text) => text.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");

// Pagefind cuts letters off a word it does not know until something matches: "telefon" would find "tel".
// More than an ending cut off (three letters) means that no letter has the word.
async function search(text, options) {
  const { results } = await pagefind.search(text, options);
  if (!results.length || text.includes('"')) return results;
  const hit = await results[0].data(), there = fold(hit.meta.title + " " + hit.content).split(/[^\p{L}\p{N}]+/u);
  const wanted = fold(text).split(/[^\p{L}\p{N}]+/u).filter(Boolean);
  const known = (word) => there.some((w) => w.startsWith(word.slice(0, Math.max(Math.min(3, word.length), word.length - 3))));
  return wanted.every(known) ? results : [];
}

async function add() {
  const mine = latest, part = await Promise.all(results.slice(shown, shown + STEP).map((r) => r.data()));
  if (mine !== latest) return;
  for (const hit of part) {
    const li = document.createElement("li"), h = document.createElement("h2"), a = document.createElement("a");
    const facts = document.createElement("p"), text = document.createElement("p");
    a.href = link(hit.url);
    a.textContent = danish ? hit.meta.title : hit.meta.title.replace(" til ", " to ");
    facts.className = "facts";
    facts.textContent = date(hit.meta.dato);
    text.innerHTML = hit.excerpt; // Pagefind has escaped the text and added <mark>
    h.append(a);
    li.append(h, facts, text);
    hits.append(li);
  }
  shown += part.length;
  more.hidden = shown >= results.length;
}

const filters = () => Object.fromEntries(["tid", "sprog"].filter((n) => form.elements[n].value).map((n) => [n, form.elements[n].value]));

async function show() {
  const mine = ++latest, query = form.elements.q.value.trim(), order = form.elements.orden.value;
  if (!query) {
    hits.textContent = status.textContent = "";
    more.hidden = variants.hidden = true;
    results = [];
    return;
  }
  try {
    if (!pagefind) {
      pagefind = await import("../pagefind/pagefind.js");
      await pagefind.options({ excerptLength: 30 });
    }
    const found = await search(query, { filters: filters(), ...(order && { sort: { dato: order } }) });
    if (mine !== latest) return;
    results = found;
  } catch (e) {
    status.textContent = words.failed;
    throw e;
  }
  hits.textContent = "";
  shown = 0;
  status.textContent = !results.length ? words.nothing : results.length === 1 ? words.found_one : words.found.replace("%1", number(results.length));
  await add();
  const others = [];
  for (const text of spellings(query)) {
    const count = (await search(text, { filters: filters() })).length;
    if (count) others.push([text, count]);
  }
  if (mine !== latest) return;
  variants.hidden = !others.length;
  variants.textContent = words.also_try;
  for (const [text, count] of others) {
    const a = document.createElement("a"), address = new URLSearchParams(location.search);
    address.set("q", text);
    a.href = "?" + address;
    a.textContent = text;
    variants.append(" ", a, ` (${number(count)})`);
  }
}

function read() {
  const query = new URLSearchParams(location.search);
  for (const f of fields) {
    f.value = query.get(f.name) || "";
    if (f.options && f.selectedIndex < 0) f.selectedIndex = 0;
  }
}

let wait;
form.addEventListener("input", () => {
  const query = new URLSearchParams();
  for (const f of fields) if (f.value) query.set(f.name, f.value);
  history.replaceState(null, "", location.pathname + (String(query) && "?" + query));
  clearTimeout(wait);
  wait = setTimeout(show, 250);
});
form.addEventListener("submit", (e) => { e.preventDefault(); clearTimeout(wait); show(); });
more.querySelector("button").addEventListener("click", async () => {
  const next = hits.children.length;
  await add();
  hits.children[next]?.querySelector("a").focus();
});
addEventListener("popstate", () => { read(); show(); });
form.hidden = false;
read();
show();
