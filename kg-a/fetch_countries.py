"""Download the Wikipedia source pages for countries.xlsx into ../sources/kg-a-raw (relative to this script).

Usage (from this folder):
  uv run --with pandas --with lxml --with openpyxl --with requests python fetch_countries.py [page ...]
"""
import sys, requests, pathlib
HERE = pathlib.Path(__file__).resolve().parent
out = HERE.parent / "sources" / "kg-a-raw"
out.mkdir(parents=True, exist_ok=True)
H = {"User-Agent": "countries-xlsx-builder/1.0 (educational script; python-requests)"}
for p in sys.argv[1:] or ["List_of_countries_and_dependencies_by_population",
          "List_of_countries_and_dependencies_by_area",
          "List_of_sovereign_states_and_dependent_territories_by_continent",
          "List_of_national_capitals"]:
    r = requests.get("https://en.wikipedia.org/wiki/" + p, headers=H, timeout=60)
    r.raise_for_status()
    print(p, r.status_code, len(r.text))
    (out / (p + ".html")).write_text(r.text, encoding="utf-8")
