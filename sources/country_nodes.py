"""Build one node per country (from the Info sheet) plus continent and capital nodes.

Reads graphify-out/converted/<countries>.md (the converted countries.xlsx) and writes
graphify-out/.graphify_countries.json in graphify's extraction format.
Run from the project root: python country_nodes.py <converted.md>
"""
import json
import re
import sys
from pathlib import Path

md_path = Path(sys.argv[1])
SRC = str(md_path.resolve())                      # absolute, like the subagent's source_file
STEM = "graphify_out_converted_" + re.sub(r"[^\w]+", "_", md_path.stem.casefold()).strip("_")


def nid(kind, name):
    return f"{STEM}_{kind}_" + re.sub(r"[^\w]+", "_", name.casefold()).strip("_")


# --- parse the markdown sheets -------------------------------------------------
sheets, cur, lines_of = {}, None, {}
for lineno, line in enumerate(md_path.read_text(encoding="utf-8").splitlines(), 1):
    m = re.match(r"## Sheet: (.+)", line)
    if m:
        cur = m.group(1).strip()
        sheets[cur] = []
        continue
    if cur and line.startswith("|") and not line.startswith("| ---"):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        sheets[cur].append((lineno, cells))

def rows(name):
    header, *body = sheets[name]
    cols = header[1]
    return [(ln, dict(zip(cols, cells))) for ln, cells in body]

def num(v):
    try:
        f = float(v)
        return int(f) if f.is_integer() else f
    except (TypeError, ValueError):
        return None

pop = {r["Country"]: (ln, r) for ln, r in rows("Population")}
area = {r["Country"]: (ln, r) for ln, r in rows("Area")}

nodes, edges = {}, []
def node(id_, label, kind, loc, **extra):
    if id_ not in nodes:
        nodes[id_] = {"id": id_, "label": label, "file_type": "concept", "node_kind": kind,
                      "source_file": SRC, "source_location": loc, **extra}
    return id_

def edge(s, t, rel, loc, **extra):
    edges.append({"source": s, "target": t, "relation": rel, "confidence": "EXTRACTED",
                  "confidence_score": 1.0, "source_file": SRC, "source_location": loc,
                  "weight": 1.0, **extra})

no_pop, no_area, no_cap = [], [], []
info_rows = rows("Info")
# graphify merges nodes that share a label, so a capital named like a country
# (Singapore, Monaco, ...) would collapse into the country: label those "X (capital)".
country_names = {r["Country"].casefold() for _, r in info_rows}
# Capitals with the same name that are different places (checked by hand):
# Kingston (Jamaica) vs Kingston (Norfolk Island); Oranjestad (Aruba) vs Oranjestad (Sint Eustatius).
# London, Nicosia and Jerusalem are genuinely shared and stay single nodes.
HOMONYMS = {"Kingston", "Oranjestad"}
for ln, r in info_rows:
    name = r["Country"]
    attrs = {"info_source": "Info sheet"}
    if name in pop:
        pln, p = pop[name]
        attrs.update(population=num(p["Population"]), population_date=p["Date"],
                     population_source=f"Population sheet (L{pln})")
    else:
        no_pop.append(name)
    if name in area:
        aln, a = area[name]
        attrs.update(area_km2=num(a["Area_km2"]), area_source=f"Area sheet (L{aln})")
    else:
        no_area.append(name)
    c = node(nid("country", name), name, "country", f"L{ln}", **attrs)

    for cont in filter(None, (x.strip() for x in r["Continent"].split(";"))):
        edge(c, node(nid("continent", cont), cont, "continent", None), "located_in", f"L{ln}")

    caps = [x.strip() for x in r["Capital"].split(";") if x.strip() and x.strip().casefold() != "none"]
    if not caps:
        no_cap.append(name)
        if r["Capital"].strip():
            nodes[c]["capital_note"] = r["Capital"].strip()   # e.g. Tokelau: "none"
    for cap in caps:
        m = re.match(r"(.+?)\s*\((.+)\)$", cap)
        cap_name, role = (m.group(1), m.group(2)) if m else (cap, None)
        extra = {"capital_role": role} if role else {}
        if cap_name in HOMONYMS:          # different towns that share a name
            cap_key, label = f"{cap_name} {name}", f"{cap_name} ({name})"
        else:
            cap_key = cap_name
            label = f"{cap_name} (capital)" if cap_name.casefold() in country_names else cap_name
        edge(c, node(nid("capital", cap_key), label, "capital", None), "has_capital", f"L{ln}", **extra)

out = {"nodes": list(nodes.values()), "edges": edges, "hyperedges": []}
Path("graphify-out/.graphify_countries.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
kinds = {}
for n in nodes.values():
    kinds[n["node_kind"]] = kinds.get(n["node_kind"], 0) + 1
print("nodes by kind:", kinds, "| edges:", len(edges))
print(f"no Population row ({len(no_pop)}):", no_pop)
print(f"no Area row ({len(no_area)}):", no_area)
print(f"no capital ({len(no_cap)}):", no_cap)
