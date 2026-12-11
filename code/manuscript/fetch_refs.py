"""Verify references by DOI and build docs/manuscript/refs.bib (project rule: no reference enters refs.bib unless
its DOI resolves). Uses doi.org content negotiation (Crossref and DataCite). Only DOIs are sent; nothing else.
Output: docs/manuscript/refs.bib, docs/manuscript/refs_verification.csv (key, doi, status, title as returned).
Run: .venv\\Scripts\\python.exe code\\manuscript\\fetch_refs.py
"""
import csv, os, re, time
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "docs", "manuscript"); os.makedirs(OUT, exist_ok=True)
REFS = {  # key: DOI
    "singer2016": "10.1001/jama.2016.0287", "seymour2016": "10.1001/jama.2016.0288",
    "johnson2023mimic": "10.1038/s41597-022-01899-x", "pollard2018eicu": "10.1038/sdata.2018.178",
    "xu2022zigong": "10.3389/fpubh.2022.852410", "nwicu2024": "10.13026/s84w-1829",
    "goldberger2000": "10.1161/01.CIR.101.23.e215", "collins2024tripodai": "10.1136/bmj-2023-078378",
    "moons2025probastai": "10.1136/bmj-2024-082505", "steegen2016": "10.1177/1745691616658637",
    "simonsohn2020": "10.1038/s41562-020-0912-z", "silberzahn2018": "10.1177/2515245917747646",
    "vancalster2019": "10.1186/s12916-019-1466-7", "riley2024extval": "10.1136/bmj-2023-074820", "riley2024samplesize": "10.1136/bmj-2023-074821",
    "vickers2006": "10.1177/0272989X06295361", "austin2019ici": "10.1002/sim.8281",
    "gromping2007": "10.1198/000313007X188252", "johnson2018sepsisdef": "10.1097/CCM.0000000000002965",
    "singh2022eicu": "10.1371/journal.pdig.0000023", "vandewater2024yaib": "10.48550/arXiv.2306.05109",
    "bennett2023ricu": "10.1093/gigascience/giad041", "riley2011pi": "10.1136/bmj.d549",
    "dersimonian1986": "10.1016/0197-2456(86)90046-2", "futoma2020": "10.1016/S2589-7500(20)30186-2",
    "steyerberg2016iecv": "10.1016/j.jclinepi.2015.04.005",
    # added 28 Nov 2026 after the final literature check
    "cohen2024": "10.1038/s41598-024-51989-6", "meyereschenbach2026": "10.1093/jamia/ocag144",
    "verboom2019": "10.1186/s40560-019-0400-6", "cox2023": "10.1097/CCM.0000000000005712",
    "rockenschaub2025": "10.1186/s12911-024-02830-7", "riley2023multiverse": "10.1186/s12916-023-03212-y",
    "tranchellini2026": "10.1038/s41746-026-02364-4", "dutta2026": "10.1001/jamanetworkopen.2026.5599",
    "do2026": "10.2196/72083", "allyn2026": "10.1186/s13054-026-06034-5", "moor2023": "10.1016/j.eclinm.2023.102124",
    "raith2017": "10.1001/jama.2016.20328",
    # added 2 Dec 2026 (literature review; DOIs re-verified)
    "meyereschenbach2026preprint": "10.64898/2026.11.12.26367959", "mackensen2026": "10.21203/rs.3.rs-10691529/v1",
    "yamamoto2026": "10.64898/2026.04.05.26350209", "yao2026": "10.21203/rs.3.rs-11054375/v1",
    "rodemund2023sicdb": "10.1007/s00134-023-07046-3",
    "lim2024inspire": "10.1038/s41597-024-03517-4", "inspire2025physionet": "10.13026/1eay-yc85",
}
H = {"Accept": "application/x-bibtex; charset=utf-8", "User-Agent": "academic-reference-check/1.0"}
bib, rows = [], []
for key, doi in REFS.items():
    try:
        r = requests.get(f"https://doi.org/{doi}", headers=H, timeout=30)
        r.encoding = "utf-8"  # 11 Dec 2026: doi.org BibTeX is UTF-8; requests guessed cp1252 and broke en dashes
        ok = r.status_code == 200 and r.text.lstrip().startswith("@")
    except requests.RequestException as e:
        ok, r = False, None
    title = ""
    if ok:
        b = re.sub(r"^@(\w+)\{[^,]*,", lambda m: f"@{m.group(1)}{{{key},", r.text.strip(), count=1)
        m = re.search(r"title\s*=\s*\{(.+?)\}\s*,", b); title = m.group(1) if m else ""
        bib.append(b)
    rows.append({"key": key, "doi": doi, "status": "VERIFIED" if ok else f"FAILED ({getattr(r, 'status_code', 'error')})",
                 "title_returned": title})
    time.sleep(0.5)
open(os.path.join(OUT, "refs.bib"), "w", encoding="utf-8").write(
    re.sub(r",\s*month=[A-Za-z]+", "", "\n\n".join(bib)) + "\n")  # month names break sn-nature.bst
with open(os.path.join(OUT, "refs_verification.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows:
    print(r["status"][:8], r["key"], "|", r["title_returned"][:90])
