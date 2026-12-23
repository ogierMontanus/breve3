"""Read the TEI files: the facts about each letter, and its text rendered with opm."""

import html
import os
import re
from pathlib import Path

from lxml import etree

TEI = "{http://www.tei-c.org/ns/1.0}"
XML = "{http://www.w3.org/XML/1998/namespace}"

_project = None


def read_person(e):
    name = e.findtext(f"{TEI}persName")
    birth, death = e.find(f"{TEI}birth"), e.find(f"{TEI}death")
    return {"id": e.get(f"{XML}id").removeprefix("person-"), "sort": name,
            "born": "" if birth is None else birth.get("when")[:4], "died": "" if death is None else death.get("when")[:4],
            "notes": [n.text for n in e.iterfind(f"{TEI}note") if not n.text.startswith('Se "')]}


def read_persons(path):
    return {p["id"]: p for p in map(read_person, etree.parse(path).iter(f"{TEI}person"))}


def outside(url, text):
    """A link to another site: opens in a new tab and says so."""
    return (f'<a href="{html.escape(url)}" target="_blank" rel="noopener noreferrer">{text}'
            f'<span aria-hidden="true"> ↗</span><span class="sr-only">{{new_tab}}</span></a>')


def finish(body, known):
    """Adapt opm's output: no links to letters that do not exist, and marked links to other sites."""
    def link(m):
        url, text = html.unescape(m[1]), m[2]
        if url.startswith("../"):
            return f'<a href="{url}">{text}</a>' if url.strip("./") in known else text
        return outside(url, text) if re.match("https?://", url) else text

    body = re.sub(r"</?body[^>]*>", "", body)
    body = re.sub(r'<a\b[^>]*?href="([^"]*)"[^>]*>(.*?)</a>', link, body, flags=re.S)
    if bare := re.fullmatch(r"\s*(?:<[^>]+>\s*)*(https?://[^\s<]+)\s*(?:</[^>]+>\s*)*", body):
        body = f"<p>{outside(html.unescape(bare[1]), bare[1])}</p>"
    return re.sub(r' class="tei-(?:p|text|body|table|row|cell|ref)[^"]*"', "", body).strip()


def start():
    """Load opm once in each process."""
    global _project
    from opm import Project
    _project = Project.load()


def start_worker(folder):
    """As start(), for processes that run side by side."""
    import opm.resources
    # opm copies its own stylesheets to one shared folder for every text, and on
    # Windows the processes would lock them for each other. Give each its own folder.
    own = Path(folder) / str(os.getpid())
    opm.resources.user_opm_cache_dir = lambda: own
    start()


def stylesheet():
    """The styles that breve.odd sets, without opm's general ones."""
    return _project.module("web").ODD_GENERATED_CSS.partition("/* Model rendition styles */")[2]


def render(tree, xpath):
    """opm needs a document with a text, so a part of the header is wrapped in one."""
    if xpath == "//text":
        return _project.transform(tree, mode="web", xpath=xpath)
    e = tree.find(xpath)
    if e is None:
        return ""
    root = etree.fromstring(f'<TEI xmlns="{TEI[1:-1]}"><text><body/></text></TEI>')
    root[0][0].extend(list(e))
    return _project.transform(root.getroottree(), mode="web", xpath="//text")


def read(path, known):
    """One letter: its facts and its text as HTML."""
    tree = etree.parse(path)
    root = tree.getroot()
    corresp, source = root.find(f".//{TEI}correspDesc"), root.find(f".//{TEI}sourceDesc")
    text = root.find(f"{TEI}text")

    def action(kind):
        return corresp.find(f"{TEI}correspAction[@type='{kind}']")

    def persons(kind):
        return [(p.get("key", "").removeprefix("person-"), p.text) for p in action(kind).iterfind(f"{TEI}persName")]

    def bibl(kind):
        return [", ".join(x.text for x in b if x.text) for b in source.iterfind(f"{TEI}bibl[@type='{kind}']")]

    date = action("sent").find(f"{TEI}date")
    return {
        "id": root.get(f"{XML}id").removeprefix("breve-"), "date": date.get("when", ""), "date_note": date.text or "",
        "from": persons("sent"), "to": persons("received"), "place": action("sent").findtext(f"{TEI}placeName") or "",
        "languages": [e.get("ident") for e in root.iterfind(f".//{TEI}language")],
        "originals": [(m.findtext(f"{TEI}repository"), m.findtext(f"{TEI}idno") or "") for m in source.iter(f"{TEI}msIdentifier")],
        "text_from": bibl("text"), "facsimiles": bibl("facsimile"),
        "museum": [r.get("target") for r in source.iterfind(f"{TEI}bibl[@type='museum']/{TEI}ref")],
        "brevbase": source.find(f"{TEI}bibl[@type='brevbase']/{TEI}ref").get("target"),
        "about": finish(render(tree, f".//{TEI}note[@type='about']"), known),
        "steps": {r.get("type"): r.get("target")[6:-4] for r in corresp.iterfind(f"{TEI}correspContext/{TEI}ref")
                  if r.get("subtype") == "correspondence"},
        "state": text.get("type"), "lang": text.get(f"{XML}lang", ""), "has_notes": text.find(f".//{TEI}ptr") is not None,
        "body": finish(render(tree, "//text"), known) if text.get("type") in ("text", "pointer") else "",
    }


def read_many(paths, known):
    return [read(p, known) for p in paths]
