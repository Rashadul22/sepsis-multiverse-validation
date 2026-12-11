"""Tidy docs/manuscript/refs.bib for sn-nature.bst (idempotent; run after fetch_refs.py, before make_numbers.py copies it).
- Protects acronyms and proper nouns in titles with braces (the style sentence-cases titles: 'ICU' -> 'icu').
- Removes stray trailing '*' in titles (publisher footnote marks).
- Uses https://doi.org/ instead of http://dx.doi.org/ in url fields.
"""
import io
import re
import sys

PATH = sys.argv[1] if len(sys.argv) > 1 else r"H:\sepsis-paper\docs\manuscript\refs.bib"
PROPER = {"Sepsis-3", "Sepsis-III", "Achilles", "Bayesian", "R", "R’s", "R's", "China", "Zigong"}


def protect(word):
    core = word.strip("():,;.")
    if not core or core.startswith("{"):
        return word
    caps = sum(ch.isupper() for ch in core)
    if re.fullmatch(r"[A-Z][a-z]+(-[A-Z][a-z]+)+", core):  # Multi-Center, In-Hospital: ordinary words
        caps = 0
    if core in PROPER or caps >= 2 or (caps >= 1 and any(ch.isdigit() for ch in core) and core[0].isupper()):
        return word.replace(core, "{" + core + "}", 1)
    return word


def fix_title(m):
    t = m.group(1).rstrip("*").strip()
    if t.startswith("{") and t.endswith("}"):
        return m.group(0)
    t = " ".join(protect(w) for w in t.split(" "))
    return "title={" + t + "}"


s = io.open(PATH, encoding="utf-8").read()
s = re.sub(r"(?<![a-z])title\s*=\s*\{((?:[^{}]|\{[^{}]*\})*)\}", fix_title, s)
s = s.replace("url={http://dx.doi.org/", "url={https://doi.org/")
s = re.sub(r"author=\{\s*and\s+", "author={", s)
# preprints (posted content) have no journal field; name the server so the style prints a source (2 Dec 2026)
for pref, server in [("10.64898/", "medRxiv (preprint)"), ("10.21203/rs.", "Research Square (preprint)"),
                     ("10.1101/", "medRxiv (preprint)")]:
    s = re.sub(r"(@\w+\{[^,]+,(?:(?!\n@)[\s\S])*?DOI=\{" + re.escape(pref) + r"[^}]*\})",
               lambda m: m.group(1) if "journal={" in m.group(1) else m.group(1) + ", journal={" + server + "}", s)  # Crossref sometimes returns an empty first author
s = re.sub(r"pages=\{([^{}–-]+)[–-]\1\}", r"pages={\1}", s)  # 'd549–d549' -> 'd549'
io.open(PATH, "w", encoding="utf-8").write(s)
print("tidied", PATH, "entries:", s.count("\n@") + s.startswith("@"))
