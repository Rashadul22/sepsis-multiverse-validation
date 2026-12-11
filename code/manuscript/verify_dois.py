"""Verify DOIs collected in the 28 Nov 2026 literature check by content negotiation at doi.org (works for
Crossref and DataCite DOIs). Writes docs/literature_check/doi_check_20261128.csv: doi, ok, title, container, year, first
author. No data leaves the PC except the DOI strings themselves.
"""
import csv, os, sys, time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DOIS = sys.argv[1:] or [
    "10.1038/s41598-024-51989-6", "10.1093/jamia/ocag144", "10.1186/s40560-019-0400-6", "10.1097/CCE.0000000000000199",
    "10.1093/bja/aex234", "10.1097/CCM.0000000000005712", "10.1186/s12911-024-02830-7", "10.1186/s13054-026-06034-5",
    "10.1097/MD.0000000000049009", "10.1001/jama.2016.20328", "10.1001/jamanetworkopen.2026.5599", "10.2196/72083",
    "10.1186/s12916-023-03212-y", "10.1097/CCM.0000000000003029", "10.48550/arXiv.2306.05109",
    "10.64898/2026.11.19.26367722", "10.48550/arXiv.2510.24500", "10.1016/j.eclinm.2023.102124",
    "10.48550/arXiv.2303.15354", "10.14293/PR2199.004180.v1", "10.1001/jamanetworkopen.2026.0181",
    "10.1038/s41746-026-02364-4", "10.64898/2026.03.17.26348414", "10.1177/25152459261434881",
    "10.1093/gigascience/giad041"]
rows = []
for d in DOIS:
    try:
        r = requests.get(f"https://doi.org/{d}", headers={"Accept": "application/vnd.citationstyles.csl+json"},
                         timeout=30)
        if r.status_code == 200:
            j = r.json()
            t = j.get("title"); t = t[0] if isinstance(t, list) else t
            c = j.get("container-title"); c = c[0] if isinstance(c, list) and c else (c or j.get("publisher", ""))
            y = (j.get("issued", {}).get("date-parts") or [[None]])[0][0]
            a = (j.get("author") or [{}])[0].get("family", "")
            rows.append(dict(doi=d, ok=True, title=t, container=c, year=y, first_author=a))
        else:
            rows.append(dict(doi=d, ok=False, title=f"HTTP {r.status_code}", container="", year="", first_author=""))
    except Exception as e:  # noqa: BLE001
        rows.append(dict(doi=d, ok=False, title=f"error {type(e).__name__}", container="", year="", first_author=""))
    time.sleep(0.4)
out = os.path.join(ROOT, "docs", "literature_check", "doi_check_20261128.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows:
    print("OK " if r["ok"] else "NO ", r["doi"], "|", r["first_author"], r["year"], "|", str(r["title"])[:90], "|",
          str(r["container"])[:40])
