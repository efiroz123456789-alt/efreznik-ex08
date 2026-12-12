"""Build countries.xlsx (next to this script) from the pages in ../sources/kg-a-raw.

Usage (from this folder):
  uv run --with pandas --with lxml --with openpyxl --with requests python build_countries.py [raw_dir] [output.xlsx]
"""
import sys, re, io, pathlib, datetime as dt, pandas as pd
from lxml import html as LH
from openpyxl import Workbook
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.utils import get_column_letter
sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).resolve().parent
RAW = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "sources" / "kg-a-raw"
OUT = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "countries.xlsx"
W = "https://en.wikipedia.org/wiki/"
P_POP, P_AREA = "List_of_countries_and_dependencies_by_population", "List_of_countries_and_dependencies_by_area"
P_CONT, P_CAP = "List_of_sovereign_states_and_dependent_territories_by_continent", "List_of_national_capitals"
def rd(n): return (RAW / f"{n}.html").read_text(encoding="utf-8")
def retrieved(n): return dt.date.fromtimestamp((RAW / f"{n}.html").stat().st_mtime)
def clean(s):
    s = re.sub(r"\[[^\]]*\]", "", str(s)).replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip()

# trailing "(sovereign)" notes dropped so one name is used everywhere
SOV = {"UK","US","China","France","Netherlands","Denmark","Australia","New Zealand","Norway",
       "Finland","Chile","Argentina","disputed","Unclaimed"}
ALIAS = {
 "Gambia, The":"Gambia","The Gambia":"Gambia","Bahamas, The":"Bahamas","The Bahamas":"Bahamas",
 "Congo":"Republic of the Congo","Congo, Republic of the":"Republic of the Congo",
 "Congo, Democratic Republic of the":"Democratic Republic of the Congo",
 "East Timor":"Timor-Leste","Ivory Coast (Côte d'Ivoire)":"Ivory Coast",
 "United States Virgin Islands":"U.S. Virgin Islands","Virgin Islands of the United States":"U.S. Virgin Islands",
 "Virgin Islands":"British Virgin Islands","Åland Islands":"Åland",
 "Sahrawi Arab Democratic Republic":"Western Sahara",
 "Korea, North":"North Korea","Korea, South":"South Korea","Democratic People's Republic of Korea":"North Korea",
 "Burma":"Myanmar","Holy See":"Vatican City","Macedonia":"North Macedonia","Pridnestrovie":"Transnistria",
 "China, Republic of":"Taiwan","Falklands":"Falkland Islands","Guernsey, Bailiwick of":"Guernsey",
 "Bailiwick of Guernsey":"Guernsey","Bailiwick of Jersey":"Jersey","Commonwealth of Puerto Rico":"Puerto Rico",
 "Commonwealth of the Northern Mariana Islands":"Northern Mariana Islands",
 "Saint Helena":"Saint Helena, Ascension and Tristan da Cunha",
}
def canon(name):
    n = clean(name)
    m = re.fullmatch(r"(.*\S)\s*\(([^()]*)\)", n)
    if m and m.group(2) in SOV: n = m.group(1)
    return ALIAS.get(n, n)

# Population
pop = pd.read_html(io.StringIO(rd(P_POP)))[0]
pop = pop[pop["Location"].notna()]
rows_pop = []
for _, r in pop.iterrows():
    c = canon(r["Location"])
    if c == "World": continue
    p = r["Population"]
    rows_pop.append([c, int(p) if pd.notna(p) else None, clean(r["Date"]) if pd.notna(r["Date"]) else None])

# Area (total km2 = number before the "(mi2)" part)
area = pd.read_html(io.StringIO(rd(P_AREA)))[1]
rows_area = []
for _, r in area.iterrows():
    c = canon(r["Country / dependency"])
    if c in ("Earth", "nan", ""): continue
    m = re.match(r"\s*([\d,]+(?:\.\d+)?)", clean(r["Total in km2 (mi2)"]))
    v = float(m.group(1).replace(",", "")) if m else None
    rows_area.append([c, int(v) if v is not None and v.is_integer() else v])

# Continent (section heading of each table)
doc = LH.fromstring(rd(P_CONT))
CONTS = {"Africa":"Africa","Asia":"Asia","Europe":"Europe","North_America":"North America",
         "Oceania":"Oceania","South_America":"South America"}
cont = {}
for t in doc.xpath("//table[contains(@class,'wikitable')]"):
    h = t.xpath("preceding::h2[1]/@id")
    if not h or h[0] not in CONTS: continue
    for tr in t.xpath(".//tr"):
        cells = tr.xpath("./td")
        if not cells: continue
        txt = clean(cells[0].text_content())
        if not txt or txt[0] in "↓↑" or txt == "Common and formal names": continue
        if "→" in txt:
            txt = re.sub(r"^See | listing$", "", txt.split("→", 1)[1].strip()).strip()
        else:
            txt = txt.split(" – ")[0]
        c = canon(txt)
        cont.setdefault(c, [])
        if CONTS[h[0]] not in cont[c]: cont[c].append(CONTS[h[0]])

# Capitals
cap = pd.read_html(io.StringIO(rd(P_CAP)))[1]
caps = {}
for _, r in cap.iterrows():
    city = clean(r["City/Town"])
    if "former capital" in city: continue
    c = canon(r["Country/Territory"])
    caps.setdefault(c, [])
    if city not in caps[c]: caps[c].append(city)

rows_info = [[c, "; ".join(cont[c]), "; ".join(caps[c]) if c in caps else None] for c in sorted(cont)]

# Diagnostics: names that do not match across sheets
P = {r[0] for r in rows_pop}
print("Area names not in Population:", [r[0] for r in rows_area if r[0] not in P])
print("Info names not in Population:", [r[0] for r in rows_info if r[0] not in P])
print("Population names not in Info:", sorted(P - set(cont)))
print("Capital names unused:", sorted(set(caps) - set(cont)))
print("Info without capital:", [r[0] for r in rows_info if not r[2]])

rows_src = [["Population", W+P_POP, retrieved(P_POP)], ["Area", W+P_AREA, retrieved(P_AREA)],
            ["Info", W+P_CONT, retrieved(P_CONT)], ["Info", W+P_CAP, retrieved(P_CAP)]]

wb = Workbook(); wb.remove(wb.active)
def sheet(name, tbl, header, rows, fmts={}):
    ws = wb.create_sheet(name); ws.append(header)
    for r in rows: ws.append(r)
    for col, f in fmts.items():
        for cell in ws[col][1:]: cell.number_format = f
    t = Table(displayName=tbl, ref=f"A1:{get_column_letter(len(header))}{len(rows)+1}")
    t.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    ws.add_table(t); ws.freeze_panes = "A2"
    for i, h in enumerate(header, 1):
        w = max(len(str(x[i-1])) if x[i-1] is not None else 0 for x in rows + [header])
        ws.column_dimensions[get_column_letter(i)].width = min(w + 3, 70)
    return ws
sheet("Population", "tblPopulation", ["Country","Population","Date"], rows_pop, {"B":"#,##0"})
sheet("Area", "tblArea", ["Country","Area_km2"], rows_area, {"B":"#,##0.##"})
sheet("Info", "tblInfo", ["Country","Continent","Capital"], rows_info)
sheet("Sources", "tblSources", ["Sheet","URL","Retrieved"], rows_src, {"C":"yyyy-mm-dd"})
wb.save(OUT)
print()
for ws in wb.worksheets: print(f"{ws.title}: {ws.max_row-1} rows")
