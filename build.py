"""Build the static site into _site/.

    python build.py            all letters
    python build.py 1850       only the letters of that year, for a quick look

Reads site.toml and local.toml (where the letters are). opm turns the TEI files
into HTML; this script adds the pages around them. The letters are only read,
never written to.
"""

import collections
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from string import Template

import letters as tei
from words import LANGUAGES, MONTHS, WORDS

HERE = Path(__file__).parent
SITE = HERE / "_site"
WRITTEN = {".html", ".css", ".js", ".json", ".txt", ".xml", ""} | {".pagefind", ".pf_meta", ".pf_index", ".pf_fragment", ".pf_filter"}
ANDERSEN = "1"
MANY = 1500  # a person with more letters than this gets a list of correspondents instead
esc = html.escape


def load(name):
    path = HERE / name
    if not path.exists():
        sys.exit(f"{name} is missing. Copy local.example.toml and fill it in.")
    return tomllib.loads(path.read_text(encoding="utf-8"))


def alphabetical(name):
    """Danish order: æ, ø and å come last, and aa counts as å."""
    name = re.sub(r"[^\w ,]", "", name.lower()).strip().replace("aa", "å").replace(",", "!")
    name = name.translate(str.maketrans("éèêëáàâôóòúíçüÿ", "eeeeaaaoooui" + "cyy"))
    return name.translate({ord("æ"): "{", ord("ä"): "{", ord("ø"): "|", ord("ö"): "|", ord("å"): "}"})


def initial(name):
    return {"{": "Æ", "|": "Ø", "}": "Å"}.get(first := alphabetical(name)[:1], first.upper())


class Site:
    def __init__(self, config, letters, persons):
        self.config, self.letters, self.persons = config, letters, persons
        self.layout = Template((HERE / "templates/page.html").read_text(encoding="utf-8"))
        self.addresses = []
        self.with_text = sum(e["state"] == "text" for e in letters)
        self.years = collections.defaultdict(list)
        self.of = collections.defaultdict(list)
        for e in letters:
            self.years[e["date"][:4]].append(e)
            for n in dict.fromkeys(n for n, _ in e["from"] + e["to"] if n):
                self.of[n].append(e)
        self.name = {}
        for e in letters:
            self.name |= {n: name for n, name in e["from"] + e["to"] if n}

    # Pages

    def write(self, path, title, description, body, lang):
        """Write one page. In body, {root} stands for the way back to the front page, {home} to the front page in this language."""
        w, test = WORDS[lang], self.config["test"]
        full = f"en/{path}".rstrip("/") if lang == "en" else path
        root, file, head = "../" * len([p for p in full.split("/") if p]), SITE / full / "index.html", ""
        if path == "404.html":  # shown at any address, so its links cannot be relative
            root, file = self.config["test_path"] if test else "/", SITE / path
        elif not test:
            address = {k: self.config["live"] + (f"/{p}/" if p else "/") for k, p in (("da", path), ("en", f"en/{path}".rstrip("/")))}
            self.addresses.append(address[lang])
            head = f'<link rel="canonical" href="{address[lang]}">\n' + "".join(
                f'<link rel="alternate" hreflang="{k}" href="{a}">\n' for k, a in address.items())
        if test or path == "404.html":
            head = '<meta name="robots" content="noindex">\n'
        root = root or "./"
        home = root + "en/" * (lang == "en")
        here = path.split("/")[0]
        links = "\n".join(f'<a href="{home}{p}/"{" aria-current=\"true\"" * (here == p)}>{w[label]}</a>'
                          for p, label in (("breve", "letters"), ("personer", "persons"), ("soeg", "full_text"), ("om", "about_site")))
        other = root + ("" if lang == "en" else "en/") + (f"{path}/" if path and path != "404.html" else "")
        links += f'\n<a href="{other}" lang="{w["other"]}">{w["other_name"]}</a>'
        body = body.replace("{root}", root).replace("{home}", home).replace("{new_tab}", w["new_tab"])
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(self.layout.substitute(
            lang=lang, title=esc(title), description=esc(description), main=body, root=root, home="en/" * (lang == "en"), head=head,
            links=links, site=w["site"], skip=w["skip"], menu=w["menu"], centre=w["centre"], rights=w["rights"],
            notice=f'<p class="notice">{self.config["notice"][lang]}</p>\n' if test else ""), encoding="utf-8", newline="\n")

    def content(self, name, lang):
        text = (HERE / "content" / ("en" if lang == "en" else "") / f"{name}.html").read_text(encoding="utf-8")
        states = collections.Counter(e["state"] for e in self.letters)
        facts = {"letters": len(self.letters), "with_text": self.with_text, "persons": len(self.of), "withheld": states["withheld"],
                 "without": states["none"], "pointers": states["pointer"], "notes": sum(e["has_notes"] for e in self.letters)}
        return re.sub(r"\{(\w+)\}", lambda m: self.number(facts[m[1]], lang) if m[1] in facts else m[0], text)

    def number(self, n, lang):
        return f"{n:,}".replace(",", "." if lang == "da" else ",")

    # Facts in words

    def date(self, e, lang):
        """5. august 1842; august 1842; 1842. What Brevbasen says about the date follows in parentheses."""
        year, month, day = (e["date"].split("-") + ["", "", ""])[:3]
        text = WORDS[lang]["undated"]
        if year:
            text = " ".join(x for x in (day and f"{int(day)}{'.' * (lang == 'da')}", month and MONTHS[lang][int(month) - 1], year) if x)
        return f"{text} ({e['date_note']})" if e["date_note"] else text

    def names(self, people, lang, link=False):
        return ", ".join(f'<a href="{{home}}personer/{n}/">{esc(name)}</a>' if link and n else esc(name if n else WORDS[lang]["unknown"])
                         for n, name in people)

    def heading(self, e, lang):
        return f"{html.unescape(self.names(e['from'], lang))} {WORDS[lang]['to_word']} {html.unescape(self.names(e['to'], lang))}"

    def languages(self, e, lang):
        return ", ".join(LANGUAGES[lang][c] for c in e["languages"])

    # Letters

    def letter(self, e, lang):
        w = WORDS[lang]
        heading, date = self.heading(e, lang), self.date(e, lang)
        steps = "".join(f'<a rel="{kind}" href="../{e["steps"][kind]}/">{text}</a>'
                        for kind, text in (("prev", f"← {w['previous']}"), ("next", f"{w['next']} →")) if kind in e["steps"])
        steps = f'<nav class="steps" aria-label="{w["correspondence"]}"><span>{w["correspondence"]}</span>{steps}</nav>' if steps else ""

        rows = [(w["date"], esc(date)), (w["from"], self.names(e["from"], lang, True)), (w["to"], self.names(e["to"], lang, True)),
                (w["place"], esc(e["place"])), (w["language"], esc(self.languages(e, lang)))]
        rows += [(w["original"], f'{esc(place)}{f"<br>{esc(number)}" if number else ""}') for place, number in e["originals"]]
        rows += [(w["text_from"], esc(w["bibliography"] if s.startswith("Se tilknyttede bibliografiposter") else s))
                 for s in e["text_from"] if e["state"] == "text"]
        rows += [(w["facsimile"], esc(s)) for s in e["facsimiles"]]
        rows += [(w["museum"], tei.outside(u, w["museum_link"])) for u in e["museum"]]
        rows += [("Brevbasen", tei.outside(e["brevbase"], f"{w['letter']} {e['id']}"))]
        facts = "\n".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in rows if v)
        address = e["brevbase"] if self.config["test"] else f"{self.config['live']}/brev/{e['id']}/"
        cite = f"{esc(heading)}, {esc(date)}. {w['letter']} {e['id']}, Brevbasen. H.C. Andersen Centret, Syddansk Universitet. {esc(address)}"
        about = f'<div lang="da"><h2>{w["about"]}</h2>{e["about"]}</div>\n' if e["about"] else ""
        notes = f"<p>{w['notes']}</p>\n" if e["has_notes"] else ""

        if e["state"] == "text":
            body = f'<div class="text"{f" lang={chr(34)}{e["lang"]}{chr(34)}" if e["lang"] else ""}>\n{e["body"]}\n</div>'
        else:
            body = f'<p class="missing">{w["state_" + e["state"]]}</p>'
            if e["state"] == "pointer":
                body += f'\n<div class="text">{e["body"]}</div>'
        # Search covers the Danish pages only; the English ones have the same texts
        search = ""
        if lang == "da" and e["state"] == "text":
            filters = [f"tid:{e['date'][:3]}0" if e["date"] else "tid:0"] + [f"sprog:{c}" for c in e["languages"]]
            search = (f' data-pagefind-body data-pagefind-filter="{", ".join(filters)}"'
                      f' data-pagefind-sort="dato:{e["date"] or "9999"}" data-pagefind-meta="dato:{e["date"]}"')
        self.write(f"brev/{e['id']}", f"{heading}, {date} – {w['site']}", f"{heading}, {date}", f"""<div class="work">
<article{search}>
<h1>{esc(heading)}</h1>
<p class="facts">{esc(date)}</p>
{body}
{steps}
</article>
<aside class="about" aria-label="{w["facts"]}">
<dl>
{facts}
</dl>
{about}{notes}<details><summary>{w["cite"]}</summary><p>{cite}</p></details>
</aside>
</div>""", lang)

    def row(self, e, lang, me=None):
        """One line in a list. On a person's own page only the other party is named."""
        w = WORDS[lang]
        if me and any(n == me for n, _ in e["from"]):
            who = f"{w['to']} {self.names(e['to'], lang)}"
        elif me:
            who = f"{w['from']} {self.names(e['from'], lang)}"
        else:
            who = esc(self.heading(e, lang))
        small = " · ".join(x for x in (self.languages(e, lang), "" if e["state"] == "text" else w["no_text"]) if x)
        return (f'<li><a href="{{home}}brev/{e["id"]}/"><span>{esc(self.date(e, lang))}</span> {who}</a>'
                f'{f" <small>{small}</small>" if small else ""}</li>')

    def rows(self, items, lang, me=None):
        return '<ul class="letters">\n' + "\n".join(self.row(e, lang, me) for e in items) + "\n</ul>"

    # Lists

    def year_links(self, lang, there):
        w = WORDS[lang]
        return '<ul class="years">\n' + "\n".join(
            f'<li><a href="{there}{y or "uden-aar"}/">{y or w["undated"]}</a> <small>{len(es)}</small></li>'
            for y, es in sorted(self.years.items(), key=lambda x: x[0] or "9999")) + "\n</ul>"

    def filter(self, lang):
        """The form above the years. assets/breve.js shows it and makes it work."""
        w = WORDS[lang]
        option = lambda value, text: f'<option value="{esc(str(value))}">{esc(str(text))}</option>'
        codes = collections.Counter(c for e in self.letters for c in e["languages"])
        places = sorted({p for e in self.letters for p, _ in e["originals"]}, key=alphabetical)
        years = [y for y in self.years if y]
        menu = lambda name, label, options: f'<label>{label}<select name="{name}">{"".join(options)}</select></label>\n'
        year = lambda name, label: (f'<label>{label}<input type="number" name="{name}" min="{min(years)}" max="{max(years)}" '
                                    f'inputmode="numeric"></label>\n')
        data = json.dumps({"months": MONTHS[lang], "languages": LANGUAGES[lang], **{k: w[k] for k in (
            "undated", "unknown", "to_word", "no_text", "some", "none")}}, ensure_ascii=False)
        return (f'<form class="filter" role="search" hidden data-words="{esc(data)}">\n'
                f'<label class="wide">{w["filter_name"]}<input type="search" name="navn" autocomplete="off"></label>\n'
                + menu("rolle", w["role"], [option("", w["role_any"]), option("fra", w["role_from"]), option("til", w["role_to"])])
                + year("fra", w["year_from"]) + year("til", w["year_to"])
                + menu("sprog", w["language"], [option("", w["all_languages"])] + [option(c, LANGUAGES[lang][c]) for c, _ in codes.most_common()])
                + menu("sted", w["original"], [option("", w["all_places"])] + [option(p, p) for p in places])
                + menu("tekst", w["text"], [option("", w["all_letters"]), option("ja", w["with_text"]), option("nej", w["without_text"])])
                + f'<p><span role="status"></span> <button type="reset" hidden>{w["reset"]}</button></p>\n</form>\n'
                  f'<ul class="letters results" hidden></ul>\n<p class="more" hidden><button type="button">{w["more"]}</button></p>\n')

    def person(self, n, lang):
        w, p, items = WORDS[lang], self.persons[n], self.of[n]
        sent = sum(any(m == n for m, _ in e["from"]) for e in items)
        received = sum(any(m == n for m, _ in e["to"]) for e in items)
        life = f"{p['born']}–{p['died']}" if p["born"] or p["died"] else ""
        count = lambda k, one, many: f"{self.number(k, lang)} {w[one if k == 1 else many]}"
        facts = " · ".join(x for x in (life, count(sent, "sent_one", "sent"), count(received, "received_one", "received")) if x)
        notes = "".join(f'<p lang="da">{esc(x)}</p>\n' for x in p["notes"])
        if len(items) > MANY:
            others = collections.Counter(m for e in items for m in dict.fromkeys(m for m, _ in e["from"] + e["to"] if m and m != n))
            listed = f'<h2>{w["correspondents"]}</h2>\n<ul class="people">\n' + "\n".join(
                f'<li><a href="{{home}}personer/{m}/">{esc(self.persons[m]["sort"])}</a> <small>{k}</small></li>'
                for m, k in sorted(others.items(), key=lambda x: (-x[1], alphabetical(self.persons[x[0]]["sort"])))) + "\n</ul>"
        else:
            listed = f'<h2>{w["letters"]}</h2>\n{self.rows(items, lang, n)}'
        self.write(f"personer/{n}", f"{self.name[n]} – {w['site']}", f"{self.name[n]}: {facts}",
                   f'<section>\n<p class="kicker">{w["person"]}</p>\n<h1>{esc(self.name[n])}</h1>\n<p class="facts">{facts}</p>\n{notes}{listed}\n</section>', lang)

    def people(self, lang):
        w, groups = WORDS[lang], collections.defaultdict(list)
        for n in sorted(self.of, key=lambda n: (alphabetical(self.persons[n]["sort"]), int(n))):
            groups[initial(self.persons[n]["sort"])].append(n)
        out = []
        for letter, ns in groups.items():
            out.append(f'<h2 id="{letter}">{letter}</h2>\n<ul class="people">')
            for n in ns:
                p = self.persons[n]
                life = f"{p['born']}–{p['died']} · " if p["born"] or p["died"] else ""
                out.append(f'<li><a href="{n}/">{esc(p["sort"])}</a> <small>{life}{len(self.of[n])}</small></li>')
            out.append("</ul>")
        jump = '<p class="jump">' + " ".join(f'<a href="#{k}">{k}</a>' for k in groups) + "</p>\n"
        self.write("personer", f"{w['persons']} – {w['site']}", w["persons_intro"],
                   f'<section>\n<h1>{w["persons"]}</h1>\n<p>{w["persons_intro"]}</p>\n{jump}' + "\n".join(out) + "\n</section>", lang)

    def lists(self, lang):
        w = WORDS[lang]
        self.write("breve", f"{w['letters']} – {w['site']}", w["letters_intro"],
                   f'<section>\n<h1>{w["letters"]}</h1>\n{self.filter(lang)}<div class="by-year">\n<h2>{w["by_year"]}</h2>\n'
                   f'{self.year_links(lang, "")}\n</div>\n</section>\n<script src="{{root}}assets/breve.js" defer></script>', lang)
        order = sorted(self.years, key=lambda y: y or "9999")
        for i, y in enumerate(order):
            label = lambda y: y or w["undated"]
            address = lambda y: f"../{y or 'uden-aar'}/"
            steps = "".join([f'<a rel="prev" href="{address(order[i - 1])}">← {label(order[i - 1])}</a>' if i else "",
                             f'<a href="../">{w["all_years"]}</a>',
                             f'<a rel="next" href="{address(order[i + 1])}">{label(order[i + 1])} →</a>' if i + 1 < len(order) else ""])
            title = f"{w['letters_from']} {y}" if y else w["undated_letters"]
            n = len(self.years[y])
            self.write(f"breve/{y or 'uden-aar'}", f"{title} – {w['site']}", title,
                       f'<section>\n<h1>{title}</h1>\n<p class="facts">{n} {w["letter_one" if n == 1 else "letter_many"]}</p>\n'
                       f'<nav class="steps" aria-label="{w["by_year"]}">{steps}</nav>\n{self.rows(self.years[y], lang)}\n</section>', lang)

    def front(self, lang):
        w = WORDS[lang]
        top = [n for n, _ in collections.Counter({n: len(es) for n, es in self.of.items() if n != ANDERSEN}).most_common(8)]
        cards = "\n".join(
            f'<li class="card"><h3><a href="{{home}}personer/{n}/">{esc(self.name[n])}</a></h3>\n<p class="facts">{len(self.of[n])} {w["letter_many"]}, '
            f'{min(e["date"][:4] for e in self.of[n] if e["date"])}–{max(e["date"][:4] for e in self.of[n])}</p></li>' for n in top)
        self.write("", w["site"], w["description"], f'{self.content("forside", lang)}\n'
                   f'<section>\n<h2>{w["largest"]}</h2>\n<ul class="cards">\n{cards}\n</ul>\n</section>\n'
                   f'<section>\n<h2>{w["by_year"]}</h2>\n{self.year_links(lang, "{home}breve/")}\n</section>', lang)

    def search(self, lang):
        w = WORDS[lang]
        option = lambda value, text: f'<option value="{value}">{text}</option>'
        decades = sorted({e["date"][:3] + "0" for e in self.letters if e["date"] and e["state"] == "text"})
        codes = collections.Counter(c for e in self.letters if e["state"] == "text" for c in e["languages"])
        data = esc(json.dumps({"months": MONTHS[lang], "languages": LANGUAGES[lang], **{k: w[k] for k in (
            "undated", "found", "found_one", "nothing", "failed", "also_try")}}, ensure_ascii=False))
        self.write("soeg", f"{w['full_text']} – {w['site']}", w["search_intro"].replace("%1", self.number(self.with_text, lang)), f"""<section>
<h1>{w["full_text"]}</h1>
<p>{w["search_intro"].replace("%1", self.number(self.with_text, lang))}</p>
<noscript><p>{w["search_noscript"]}</p></noscript>
<form class="filter" role="search" hidden data-root="{{root}}" data-home="{{home}}" data-words="{data}">
<label class="wide">{w["search_words"]}<input type="search" name="q" autocomplete="off"></label>
<label>{w["period"]}<select name="tid">{option("", w["all_periods"])}{"".join(option(d, w["decade"].replace("%1", d)) for d in decades)}</select></label>
<label>{w["language"]}<select name="sprog">{option("", w["all_languages"])}{"".join(option(c, LANGUAGES[lang][c]) for c, _ in codes.most_common())}</select></label>
<label>{w["sort"]}<select name="orden">{option("", w["by_relevance"])}{option("asc", w["oldest"])}{option("desc", w["newest"])}</select></label>
<p><span role="status"></span></p>
</form>
<p class="variants" hidden></p>
<ol class="hits"></ol>
<p class="more" hidden><button type="button">{w["more"]}</button></p>
</section>
<script src="{{root}}assets/soeg.js" type="module"></script>""", lang)

    def data(self):
        """The facts as data: for the filter here, and for other sites."""
        columns = ["id", "date", "date_note", "from", "to", "languages", "originals", "text"]
        rows = [[int(e["id"]), e["date"], e["date_note"], [int(n) for n, _ in e["from"] if n], [int(n) for n, _ in e["to"] if n],
                 e["languages"], [p for p, _ in e["originals"]], int(e["state"] == "text")] for e in self.letters]
        people = {n: [self.name[n], p["sort"], p["born"], p["died"]] for n in self.of for p in [self.persons[n]]}
        for name, value in (("breve.json", {"rights": "© H.C. Andersen Centret, Syddansk Universitet", "columns": columns, "rows": rows}),
                            ("personer.json", {"columns": ["name", "sort", "born", "died"], "rows": people})):
            (SITE / name).write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


_site = None


def write_letters(job):
    """Every process inherits or loads the site once, and writes its share of the pages."""
    numbers, lang = job
    for i in numbers:
        _site.letter(_site.letters[i], lang)
    return _site.addresses


def share(site):
    global _site
    _site = site
    site.addresses = []


def main():
    config, local = load("site.toml"), load("local.toml")
    data = (HERE / local["data"]).resolve()
    if others := [f for f in SITE.rglob("*") if f.is_file() and f.suffix not in WRITTEN and f.name != "wasm.unknown.pagefind"]:
        sys.exit(f"_site/ is emptied by every build. Move your own files out first, e.g. {others[0]}")
    files = sorted((data / "build/letters").glob("breve-*.xml"))
    if not files:
        sys.exit(f"No letters in {data}. Run this there first: python scripts/extract_brevbasen.py")
    if SITE.exists():
        shutil.rmtree(SITE)
    shutil.copytree(HERE / "assets", SITE / "assets")
    (SITE / ".nojekyll").touch()

    persons, known = tei.read_persons(data / "build/registers/persons.xml"), {f.stem[6:] for f in files}
    if year := sys.argv[1:]:
        files = [f for f in files if f'<date when="{year[0]}' in f.read_text(encoding="utf-8")]
        known = {f.stem[6:] for f in files}
    tei.start()
    size = 200
    with tempfile.TemporaryDirectory() as folder, ProcessPoolExecutor(initializer=tei.start_worker, initargs=(folder,)) as pool:
        parts = pool.map(tei.read_many, [files[i:i + size] for i in range(0, len(files), size)], [known] * len(files))
        letters = sorted((e for part in parts for e in part), key=lambda e: (e["date"] or "9999", int(e["id"])))
    for e in letters:
        e["steps"] = {k: n for k, n in e["steps"].items() if n in known}

    css = (HERE / "assets/site.css").read_text(encoding="utf-8")
    (SITE / "assets/site.css").write_text(f"{css}\n/* From breve.odd */{tei.stylesheet()}\n", encoding="utf-8", newline="\n")
    site = Site(config, letters, persons)
    for lang in ("da", "en"):
        site.front(lang)
        site.lists(lang)
        site.people(lang)
        site.search(lang)
        for n in site.of:
            site.person(n, lang)
        w = WORDS[lang]
        site.write("om", f"{w['about_site']} – {w['site']}", w["description"], f'<div class="page">\n{site.content("om", lang)}</div>', lang)
    site.write("404.html", "Siden findes ikke", "Siden findes ikke", site.content("404", "da"), "da")
    site.data()
    jobs = [(range(i, min(i + 500, len(letters))), lang) for lang in ("da", "en") for i in range(0, len(letters), 500)]
    addresses = list(site.addresses)
    with ProcessPoolExecutor(initializer=share, initargs=(site,)) as pool:
        done = [None] * len(jobs)
        for i, found in enumerate(pool.map(write_letters, jobs)):
            done[i] = found
    addresses += [a for found in done for a in found]

    (SITE / "robots.txt").write_text(f"User-agent: *\nDisallow:\n\nSitemap: {config['live']}/sitemap.xml\n", encoding="utf-8", newline="\n")
    if not config["test"]:
        (SITE / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(f"<url><loc>{a}</loc></url>\n" for a in sorted(set(addresses))) + "</urlset>\n", encoding="utf-8", newline="\n")
        (SITE / "CNAME").write_text(config["live"].removeprefix("https://") + "\n", encoding="utf-8", newline="\n")

    # One index for all languages, as the letters mix them
    subprocess.run([sys.executable, "-m", "pagefind", "--site", str(SITE), "--glob", "brev/*/index.html", "--force-language", "da",
                    "--output-subdir", "pagefind", "--quiet"], check=True, env=os.environ | {"PYTHONUTF8": "1"})
    for extra in ("pagefind-ui.js", "pagefind-ui.css", "pagefind-modular-ui.js", "pagefind-modular-ui.css", "pagefind-component-ui.js",
                  "pagefind-component-ui.css", "pagefind-highlight.js"):
        (SITE / "pagefind" / extra).unlink(missing_ok=True)
    print(f"{len(letters)} letters, {site.with_text} with text, and {len(site.of)} persons written to {SITE}")


if __name__ == "__main__":
    main()
