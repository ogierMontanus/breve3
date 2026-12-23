# The letters of H.C. Andersen as a static site

Shows Brevbasen, the letter database of the H.C. Andersen Centre: 13,586 letters to and from Andersen, 9,944 of them with a public text. No database and no server code. The site follows [hcandersen-v2](https://github.com/ogierMontanus/hcandersen-v2).

**Status:** test site for reading. Contributions from readers, facsimiles and links to other databases come later; see `docs/plan-statisk-website.md` in breve-data.

## How it works

The letters are TEI files, made in the private repository `breve-data` from an export of the database. [opm](https://opm.e-editiones.org/) turns their text into HTML with the rules in `odd/breve.odd`, and `build.py` adds the pages around them.

| Address | Content |
|---|---|
| `/brev/<number>/` | One letter. The number is the one it has in Brevbasen |
| `/breve/` | A filter by name, year, language, place of the original and text. Without JavaScript: the years |
| `/breve/<year>/`, `/breve/uden-aar/` | All letters of a year, and those without a date |
| `/personer/`, `/personer/<number>/` | Everyone who wrote or received a letter, by surname, and the letters of each |
| `/soeg/` | Search in the texts, with [Pagefind](https://pagefind.app/). Suggests older and newer spellings |
| `/om/` | About the site |
| `/en/…` | The same pages in English. The letters stay in their original languages |
| `/breve.json`, `/personer.json` | The facts as data |

| File | Purpose |
|---|---|
| `site.toml` | Test site or live site, address and notice |
| `odd/breve.odd` | How the text of a letter looks |
| `words.py`, `content/` | The words of the site in Danish and English |
| `templates/page.html`, `assets/` | Header and footer, stylesheet, filter and search |
| `letters.py` | Reads the TEI files and runs opm |
| `build.py` | Builds the site into `_site/` |
| `check.py` | Checks the finished site |
| `publish.py` | Sends the finished site to GitHub Pages |

## Build

You need Python 3.12 or later and `breve-data` in the folder beside this one.

1. `pip install -r requirements.txt`
2. In `breve-data`: `python scripts/extract_brevbasen.py`
3. Copy `local.example.toml` to `local.toml`. Change the path if `breve-data` is somewhere else.
4. `python build.py` (about a minute; `python build.py 1850` builds one year)
5. `python check.py`
6. `python -m http.server -d _site` and open <http://localhost:8000>

`check.py` stops with an error if a link is broken, if a letter has lost or gained a character compared with its TEI file, if a page loads anything from another site, or if a text or remark that the database marks as not public is on a page. It compares with the export itself, so it also catches mistakes in the extraction.

## Change how the letters look

`odd/breve.odd` can be edited in a text editor or in [OPM Studio](https://studio.e-editiones.org/), which shows the result as you type. For Studio, copy `opm.toml` and `odd/` to a new folder, add a few letters from `breve-data/build/letters` in a folder `data/`, and choose "Open project folder…" (Chrome or Edge). Copy the ODD back when you are done, and run `build.py` and `check.py`.

## Publish

Nothing is published automatically. The published pages contain the letters and are open to everyone, also while `test = true`, which only keeps search engines away.

`python publish.py` runs the checks and pushes `_site/` to the branch `gh-pages`. The workflow "Publish site" does the same on GitHub. It needs a fine-grained token that can read `breve-data` (Contents: Read-only), saved in this repository as the secret `SOURCES_TOKEN`. GitHub Pages from a private repository needs a paid plan.

With `test = false` the build has no notice, is open to search engines, and has a sitemap and a `CNAME` file with the domain in `live`. Decide the domain first.

## Rights

The letters: © H.C. Andersen Centret, Syddansk Universitet. The code: GPL 3, as in hcandersen-v2 (`LICENSE`).
