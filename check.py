"""Check _site/ after a build. Exits with an error if anything is wrong.

    python check.py
"""

import csv
import gzip
import html as entities
import os
import re
import sys
import tomllib
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from urllib.parse import unquote, urldefrag

from lxml import etree, html

HERE = Path(__file__).parent
SITE = (HERE / "_site").resolve()
TEI = "{http://www.tei-c.org/ns/1.0}"
LEAKS = {
    "local path": r"[A-Za-z]:[\\/]+Users|OneDrive|SharePoint|file://|/home/",
    "unfilled template": r"\$\{?(?:root|main|title)\b|\{(?:root|home|new_tab|letters|with_text)\}",
}
SAMPLE = 60  # letters in a row that show that a private text is on a page
_files = _private = None


def letters(text):
    """Only the letters and digits, so that spaces and punctuation around links do not matter."""
    return re.sub(r"[\W_]+", "", text)


def start(files, private):
    global _files, _private
    _files, _private = files, private


def check_page(name):
    """The errors of one page, its size, and the anchors that others may link to."""
    errors, path = [], SITE / name
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    tree = html.fromstring(text)
    for what, pattern in LEAKS.items():
        if m := re.search(pattern, text):
            errors.append(f"{name}: {what} ({m[0]})")
    ids = tree.xpath("//@id")
    if double := [i for i, n in Counter(ids).items() if n > 1]:
        errors.append(f"{name}: the id {double[0]} is used twice")
    if len(tree.xpath("//h1")) != 1:
        errors.append(f"{name}: {len(tree.xpath('//h1'))} main headings")
    if name != "404.html":  # its links start at the root of the server
        for url in set(tree.xpath("//@href | //@src")):
            if re.match(r"https?:", url):
                continue
            url, anchor = urldefrag(url)
            target = os.path.normpath(path.parent / unquote(url.split("?")[0])) if url else str(path)
            if not url or url.endswith((".", "/")):
                target = target if not url else os.path.join(target, "index.html")
            if os.path.relpath(target, SITE).replace(os.sep, "/") not in _files:
                errors.append(f"{name}: broken link {url}")
            elif anchor and not url and unquote(anchor) not in ids:
                errors.append(f"{name}: no #{anchor}")
    for src in tree.xpath("//link[@rel='stylesheet']/@href | //script/@src | //img/@src"):
        if src.startswith(("http", "//")):
            errors.append(f"{name}: loads {src} from another site")
    if tree.xpath("//script[not(@src)] | //@style | //@onclick"):
        errors.append(f"{name}: has a script or style in the page, which its security policy forbids")
    if tree.xpath("//a[starts-with(@href, 'http')][ancestor::article or ancestor::aside][not(@rel='noopener noreferrer')]"):
        errors.append(f"{name}: a link to another site does not say so")
    noindex = bool(tree.xpath("//meta[@name='robots'][contains(@content, 'noindex')]"))
    if m := re.fullmatch(r"(?:en/)?brev/(\d+)/index.html", name):
        # One field at a time, so that a date and the text after it do not look like one text
        fields = tree.xpath("//article/* | //aside//dd | //aside/div | //aside/p | //aside//details/p")
        flat = "|".join(letters("".join(e.itertext())) for e in fields)
        errors += [f"{name}: shows a text that is not public" for piece in _private.get(m[1], ()) if piece in flat]
        errors += [f"{name}: shows an internal remark" for piece in _private.get(f"remark {m[1]}", ()) if piece in flat]
    return errors, name, len(gzip.compress(raw)), noindex


def check_letter(path):
    """Every character of the TEI text must be on the page in both languages, and nothing else."""
    errors, root = [], etree.parse(path).getroot()
    number, text = path.stem[6:], root.find(f"{TEI}text")
    wanted = letters("".join(text.itertext()))
    numbers = [e.get("n") for e in text.iter(f"{TEI}ptr")]
    for folder in ("brev", "en/brev"):
        page = SITE / folder / number / "index.html"
        if not page.is_file():
            errors.append(f"{folder}/{number}: the letter has no page")
            continue
        found = html.fromstring(page.read_bytes().decode("utf-8")).xpath("//article/div[contains(@class, 'text')]")
        if not found:
            if wanted:
                errors.append(f"{folder}/{number}: the text is missing")
            continue
        marks = found[0].xpath(".//sup[@class='note']")
        if [m.text for m in marks] != numbers:
            errors.append(f"{folder}/{number}: {len(marks)} of {len(numbers)} notes are marked")
        for e in marks + found[0].xpath(".//a//span[@aria-hidden or @class='sr-only']"):  # the arrow and the words for a new tab
            e.text = ""
        if letters("".join(found[0].itertext())) != wanted:
            errors.append(f"{folder}/{number}: the text differs from the TEI file")
        if text.get("type") not in ("text", "pointer"):
            errors.append(f"{folder}/{number}: shows a text marked as {text.get('type')}")
    return errors


def private_texts(data):
    """Pieces of the texts and remarks that must not be published, straight from the export of the database."""
    out, public = {}, {}
    csv.field_size_limit(10 ** 9)
    plain = lambda markup: letters(entities.unescape(re.sub(r"<[^>]*>", "", markup)))
    with open(data / "BrevBasen.csv", encoding="cp1252", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            if not (r["ID"] or "").isdigit():
                continue
            for column in ("Tekst", "rtext"):
                text = plain(r[column] or "")
                if text in ("", "NULL"):
                    continue
                if column == "rtext":
                    if len(text) >= 20 and not text.startswith("http"):
                        out.setdefault(f"remark {r['ID']}", set()).add(text[:SAMPLE])
                elif r["Offentlighed"] == "TRUE" and r["Offentlighed5"] != "FALSE":
                    public[r["ID"]] = public.get(r["ID"], "") + text + plain(r["MetaTekst"] or "")
                else:
                    out.setdefault(r["ID"], set()).update(text[i:i + SAMPLE] for i in (0, len(text) // 2, max(0, len(text) - SAMPLE)))
    # A letter can have the same text twice, once of them public
    return {k: {p for p in pieces if len(p) >= 20 and p not in public.get(k.removeprefix("remark "), "")} for k, pieces in out.items()}


def main():
    config = tomllib.loads((HERE / "site.toml").read_text(encoding="utf-8"))
    data = (HERE / tomllib.loads((HERE / "local.toml").read_text(encoding="utf-8"))["data"]).resolve()
    files = {f.relative_to(SITE).as_posix(): f.stat().st_size for f in SITE.rglob("*") if f.is_file()}
    pages, errors = sorted(f for f in files if f.endswith(".html")), []
    private = private_texts(data)
    texts = sorted((data / "build/letters").glob("*.xml"))
    for f in files:
        if not f.startswith("pagefind/") and Path(f).suffix not in {".html", ".css", ".js", ".json", ".txt", ".xml", ""}:
            errors.append(f"unexpected file {f}")
    sizes = []
    with ProcessPoolExecutor(initializer=start, initargs=(set(files), private)) as pool:
        for found, name, size, noindex in pool.map(check_page, pages, chunksize=200):
            errors += found
            sizes.append((size / 1024, name))
            if noindex != (config["test"] or name == "404.html"):
                errors.append(f"{name}: noindex does not fit the setting test in site.toml")
        for found in pool.map(check_letter, texts, chunksize=200):
            errors += found

    css = len(gzip.compress((SITE / "assets/site.css").read_bytes())) / 1024
    sizes.sort()
    print(f"{len(pages)} pages, {len(texts)} letters, {len(private)} with something private, {sum(files.values()) / 1e6:.0f} MB in all")
    print(f"HTML and CSS per page, gzipped: {sizes[len(sizes) // 2][0] + css:.0f} KB in the middle. Largest:")
    for size, name in sizes[:-6:-1]:
        print(f"{size + css:6.0f} KB  {name}")
    if sum(files.values()) > 900e6:
        errors.append("GitHub Pages allows 1 GB")
    for e in errors[:60]:
        print("ERROR", e)
    print(f"{len(errors)} errors")
    sys.exit(bool(errors))


if __name__ == "__main__":
    main()
