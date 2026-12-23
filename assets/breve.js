// Filters all letters. Without this script the page shows the years.
(async function () {
  var form = document.querySelector(".filter"), list = document.querySelector(".results"), more = document.querySelector(".more");
  var years = document.querySelector(".by-year"), status = form.querySelector("[role=status]"), reset = form.querySelector("[type=reset]");
  var words = JSON.parse(form.dataset.words), names = ["navn", "rolle", "fra", "til", "sprog", "sted", "tekst"];
  var fields = names.map(function (n) { return form.elements[n]; });
  var STEP = 100, letters, hits = [], shown = 0;
  // The page knows its own way to the front page from the script's address
  var root = new URL("../", document.currentScript ? document.currentScript.src : location.href);

  // Spellings count as the same: å = aa, æ = ä = ae, ø = ö = oe, no accents or punctuation
  function plain(text) {
    return text.toLowerCase().replace(/å/g, "aa").replace(/[æä]/g, "ae").replace(/[øö]/g, "oe").normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "").replace(/[^\p{L}\p{N}]+/gu, " ").trim();
  }

  async function load() {
    var data = await Promise.all(["breve.json", "personer.json"].map(async function (name) {
      return (await fetch(new URL(name, root))).json();
    }));
    var people = data[1].rows, spelled = {};
    Object.keys(people).forEach(function (n) { spelled[n] = plain(people[n][0] + " " + people[n][1]); });
    var name = function (ids) { return ids.map(function (n) { return people[n][0]; }).join(", ") || words.unknown; };
    var all = function (ids) { return ids.map(function (n) { return spelled[n]; }).join(" "); };
    letters = data[0].rows.map(function (r) {
      return { id: r[0], date: r[1], note: r[2], title: name(r[3]) + " " + words.to_word + " " + name(r[4]), from: all(r[3]), to: all(r[4]),
        year: +r[1].slice(0, 4), languages: r[5], places: r[6], text: r[7] };
    });
  }

  function date(letter) {
    var part = letter.date.split("-"), danish = document.documentElement.lang === "da";
    var text = !letter.date ? words.undated : [part[2] && +part[2] + (danish ? "." : ""), part[1] && words.months[part[1] - 1], part[0]]
      .filter(Boolean).join(" ");
    return letter.note ? text + " (" + letter.note + ")" : text;
  }

  function add() {
    hits.slice(shown, shown + STEP).forEach(function (letter) {
      var li = document.createElement("li"), a = document.createElement("a"), day = document.createElement("span");
      a.href = "../brev/" + letter.id + "/";
      day.textContent = date(letter);
      a.append(day, " " + letter.title);
      li.append(a);
      var facts = [letter.languages.map(function (c) { return words.languages[c]; }).join(", "), letter.text ? "" : words.no_text].filter(Boolean);
      if (facts.length) {
        var small = document.createElement("small");
        small.textContent = facts.join(" · ");
        li.append(" ", small);
      }
      list.append(li);
    });
    shown = Math.min(shown + STEP, hits.length);
    more.hidden = shown === hits.length;
  }

  function number(n) { return n.toLocaleString(document.documentElement.lang === "da" ? "da-DK" : "en-GB"); }

  async function show() {
    var value = {};
    fields.forEach(function (f) { value[f.name] = f.value.trim(); });
    var chosen = names.some(function (n) { return n !== "rolle" && value[n]; });
    reset.hidden = !chosen;
    years.hidden = chosen;
    list.hidden = !chosen;
    if (!chosen) { more.hidden = true; status.textContent = ""; return; }
    if (!letters) await (loading = loading || load());
    var wanted = plain(value.navn).split(" ").filter(Boolean);
    hits = letters.filter(function (l) {
      var who = value.rolle === "fra" ? l.from : value.rolle === "til" ? l.to : l.from + " " + l.to;
      return wanted.every(function (w) { return who.includes(w); }) && (!value.fra || l.year >= +value.fra) &&
        (!value.til || l.year && l.year <= +value.til) && (!value.sprog || l.languages.includes(value.sprog)) &&
        (!value.sted || l.places.includes(value.sted)) && (!value.tekst || (value.tekst === "ja") === !!l.text);
    });
    list.textContent = "";
    shown = 0;
    add();
    status.textContent = (hits.length ? words.some : words.none).replace("%1", number(hits.length)).replace("%2", number(letters.length));
  }
  var loading;

  function read() {
    var query = new URLSearchParams(location.search);
    fields.forEach(function (f) { f.value = query.get(f.name) || ""; if (f.options && f.selectedIndex < 0) f.selectedIndex = 0; });
  }

  function write() {
    var query = new URLSearchParams();
    fields.forEach(function (f) { if (f.value) query.set(f.name, f.value); });
    history.replaceState(null, "", location.pathname + (String(query) && "?" + query));
  }

  form.addEventListener("input", function () { write(); show(); });
  form.addEventListener("submit", function (e) { e.preventDefault(); });
  form.addEventListener("reset", function () { setTimeout(function () { write(); show(); }); });
  more.querySelector("button").addEventListener("click", function () {
    var next = list.children.length;
    add();
    list.children[next].querySelector("a").focus();
  });
  addEventListener("popstate", function () { read(); show(); });
  form.hidden = false;
  read();
  show();
})();
