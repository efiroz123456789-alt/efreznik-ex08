"""Build nobel.xlsx from Wikipedia.

Sources (cached as HTML in ../sources/kg-b-raw):
  https://en.wikipedia.org/wiki/List_of_Nobel_laureates_by_country
  https://en.wikipedia.org/wiki/List_of_Nobel_laureates

Usage (from this folder):
  uv run --with pandas --with lxml --with openpyxl --with requests python build_nobel.py [--refresh]

--refresh re-downloads the pages even if a cached copy exists.
Country names are normalised to the names in ../kg-a/countries.xlsx (Info sheet).
No numbers are made up: values that are not a plain number on Wikipedia are left empty.
"""
import datetime as dt
import pathlib
import re
import sys
import unicodedata
import urllib.parse

import pandas as pd
import requests
from lxml import html
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

HERE = pathlib.Path(__file__).resolve().parent
RAW = HERE.parent / "sources" / "kg-b-raw"
COUNTRIES_XLSX = HERE.parent / "kg-a" / "countries.xlsx"
OUT = HERE / "nobel.xlsx"
UA = {"User-Agent": "nobel-xlsx-builder/1.0 (educational script; python-requests)"}
PAGES = {
    "by_country": "List_of_Nobel_laureates_by_country",
    "laureates": "List_of_Nobel_laureates",
}
FIRST_YEAR = 2000

# Wikipedia name -> name used in countries.xlsx (Info sheet).
ALIASES = {
    "Russia/ USSR": "Russia",
    "Russia/USSR": "Russia",
    "Russia and Soviet Union": "Russia",
    "Czechia": "Czech Republic",
    "East Timor": "Timor-Leste",
    "China, People's Republic of": "China",
    "China, Republic of": "Taiwan",
    "Congo, Democratic Republic": "Democratic Republic of the Congo",
    "Myanmar (Burma)": "Myanmar",
}


def url(page):
    return "https://en.wikipedia.org/wiki/" + page


def fetch(page, refresh):
    RAW.mkdir(parents=True, exist_ok=True)
    f = RAW / (page + ".html")
    if refresh or not f.exists():
        r = requests.get(url(page), headers=UA, timeout=60)
        r.raise_for_status()
        f.write_text(r.text, encoding="utf-8")
    retrieved = dt.date.fromtimestamp(f.stat().st_mtime).isoformat()
    return html.fromstring(f.read_text(encoding="utf-8")), retrieved


def clean(s):
    s = re.sub(r"\[[^\]]*\]", "", s or "")  # footnote markers
    return re.sub(r"\s+", " ", s.replace("\xa0", " ")).strip()


def link_key(a):
    """Article title of a wiki link, normalised, used to join the two pages."""
    href = a.get("href", "")
    title = urllib.parse.unquote(href.split("/wiki/")[-1].split("#")[0].lstrip("./"))
    return title.replace("_", " ").strip().casefold()


def known_countries():
    info = pd.read_excel(COUNTRIES_XLSX, sheet_name="Info")
    return set(info["Country"].dropna().astype(str))


def to_known(name, known):
    name = clean(name)
    name = ALIASES.get(name, name)
    return name if name in known else None


def by_country(doc, known):
    table = doc.xpath('//table[.//th[contains(., "Number of Nobel laureates")]]')[0]
    rows, skipped = [], []
    for tr in table.xpath(".//tr[td]"):
        cells = tr.xpath("./td")
        if len(cells) < 2:
            continue
        name, value = clean(cells[0].text_content()), clean(cells[1].text_content())
        if not name:
            continue
        country = to_known(name, known)
        if country is None:
            skipped.append(name)
            continue
        # "426 (429)" -> 426 laureates (number of prizes in brackets is dropped).
        m = re.fullmatch(r"(\d+)(?:\s*\(\d+\))?", value)
        if not m:
            print(f"  ByCountry: {name!r} has no plain number on Wikipedia ({value!r}); left empty")
        rows.append({"Country": country, "Laureates": int(m.group(1)) if m else None})
    if skipped:
        print("  ByCountry: not in countries.xlsx, left out:", ", ".join(skipped))
    df = pd.DataFrame(rows)
    df["Laureates"] = df["Laureates"].astype("Int64")
    return df


def fold(s):
    """Lower-case, accent-free word tokens of a name."""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return re.findall(r"[a-z]+", s.casefold())


def cat_key(s):
    w = fold(s)
    w = w[0] if w else ""
    return "economics" if w.startswith("econom") else w


class CountryIndex:
    """Countries of laureates, from the per-country sections of the by-country page.

    Each list item reads like "Name, [notes,] Category, Year". Some items link the
    name, some (e.g. the United States section) are plain text, so a laureate is
    matched by link + year first, then by year + category + surname.
    """

    def __init__(self, doc, known):
        self.by_link, self.entries, unmatched = {}, [], set()
        for h3 in doc.xpath("//h3"):
            heading = clean(h3.text_content())
            section = h3.xpath("ancestor::section[1]")
            if not section:
                continue
            country = to_known(heading, known)
            if country is None:
                unmatched.add(heading)
                continue
            for li in section[0].xpath(".//li"):
                text = clean(li.text_content())
                m = re.search(r",\s*([A-Za-z ]+?),\s*(1[89]\d\d|20\d\d)\b", text)
                if not m:
                    continue
                year, cat = int(m.group(2)), cat_key(m.group(1))
                name = text.split(",")[0]
                self.entries.append((year, cat, set(fold(name)), country))
                for a in li.xpath(".//a[@href]")[:1]:
                    if clean(a.text_content()) and clean(a.text_content()) in text.split(",")[0]:
                        self._add(self.by_link, (link_key(a), year), country)
        if unmatched:
            print("  Country sections not in countries.xlsx, ignored:", ", ".join(sorted(unmatched)))

    @staticmethod
    def _add(d, k, country):
        lst = d.setdefault(k, [])
        if country not in lst:
            lst.append(country)

    def lookup(self, a, name, year, category):
        found = list(self.by_link.get((link_key(a), year), []))
        tokens = fold(name)
        if tokens:
            surname, cat = tokens[-1], cat_key(category)
            for y, c, words, country in self.entries:
                if y == year and c == cat and surname in words and country not in found:
                    found.append(country)
        return found


def laureates(doc, index):
    table = doc.xpath("//table[.//th[contains(., 'Physics')] and .//th[contains(., 'Peace')]]")[0]
    header = [clean(" ".join(th.itertext())) for th in table.xpath(".//tr[1]/th")]
    categories = header[1:]
    rows = []
    for tr in table.xpath(".//tr[position() > 1]"):
        cells = tr.xpath("./th|./td")
        year_txt = clean(cells[0].text_content()) if cells else ""
        if not year_txt.isdigit() or int(year_txt) < FIRST_YEAR:
            continue
        if len(cells) != len(header):
            raise SystemExit(f"Unexpected row layout for {year_txt}: {len(cells)} cells")
        year = int(year_txt)
        for cat, td in zip(categories, cells[1:]):
            for a in td.xpath(".//a[@href]"):
                name = clean(a.text_content())
                if not name or "/wiki/" not in a.get("href", "") or ":" in a.get("href", "").split("/wiki/")[-1]:
                    continue
                cs = index.lookup(a, name, year, cat)
                rows.append({"Name": name, "Year": year, "Category": cat,
                             "Country": "; ".join(cs) if cs else None})
    return pd.DataFrame(rows, columns=["Name", "Year", "Category", "Country"])


def add_tables(path, names):
    wb = load_workbook(path)
    for sheet, tname in names.items():
        ws = wb[sheet]
        ref = f"A1:{get_column_letter(ws.max_column)}{max(ws.max_row, 2)}"
        t = Table(displayName=tname, ref=ref)
        t.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
        ws.add_table(t)
        for i, col in enumerate(ws.iter_cols(min_row=1, max_row=ws.max_row), start=1):
            width = max(len(str(c.value)) if c.value is not None else 0 for c in col)
            ws.column_dimensions[get_column_letter(i)].width = min(max(width + 3, 10), 60)
        ws.freeze_panes = "A2"
    wb.save(path)


def main():
    refresh = "--refresh" in sys.argv
    known = known_countries()
    doc_c, ret_c = fetch(PAGES["by_country"], refresh)
    doc_l, ret_l = fetch(PAGES["laureates"], refresh)

    df_country = by_country(doc_c, known)
    df_laur = laureates(doc_l, CountryIndex(doc_c, known))
    # ByCategory counts laureates (one per prize), so count before splitting countries.
    df_cat = (df_laur.groupby("Category", sort=False).size()
              .rename("Count").reset_index())
    # One row per laureate per country: "A; B" becomes two rows.
    n_multi = df_laur["Country"].str.contains("; ", na=False).sum()
    df_laur = (df_laur.assign(Country=df_laur["Country"].str.split("; "))
               .explode("Country", ignore_index=True))
    split_note = (f"One row per laureate per country: {n_multi} laureates listed under "
                  "several countries on the by-country page appear once for each country. "
                  "Laureates with no country there have an empty Country.")
    df_src = pd.DataFrame([
        {"Sheet": "ByCountry", "URL": url(PAGES["by_country"]), "Retrieved": ret_c, "Note": None},
        {"Sheet": "Laureates", "URL": url(PAGES["laureates"]), "Retrieved": ret_l, "Note": split_note},
        {"Sheet": "Laureates", "URL": url(PAGES["by_country"]), "Retrieved": ret_c, "Note": split_note},
        {"Sheet": "ByCategory", "URL": url(PAGES["laureates"]), "Retrieved": ret_l,
         "Note": "Laureates per category, counted once each (before the country split)."},
    ])

    # Sanity: every country value must be a name from countries.xlsx.
    used = set(df_country["Country"]) | set(df_laur["Country"].dropna())
    assert not df_laur["Country"].str.contains(";", na=False).any()
    assert used <= known, used - known

    sheets = {"ByCountry": df_country, "Laureates": df_laur,
              "ByCategory": df_cat, "Sources": df_src}
    with pd.ExcelWriter(OUT, engine="openpyxl") as xw:
        for name, df in sheets.items():
            df.to_excel(xw, sheet_name=name, index=False)
    add_tables(OUT, {"ByCountry": "tblByCountry", "Laureates": "tblLaureates",
                     "ByCategory": "tblByCategory", "Sources": "tblSources"})

    missing = df_laur["Country"].isna().sum()
    print(f"Wrote {OUT}")
    for name, df in sheets.items():
        print(f"  {name}: {len(df)} rows")
    print(f"  (Laureates without a country on the by-country page: {missing})")


if __name__ == "__main__":
    main()
