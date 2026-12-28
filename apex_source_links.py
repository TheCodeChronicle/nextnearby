"""Exact, reviewed Apex document URL repairs; no project status overrides."""
REPAIRS = {
    "fid:574": ("https://www.apexnc.org/DocumentCenter/View/54548", "https://www.apexnc.org/DocumentCenter/View/54548/Ashburn-Revised"),
    "fid:709": ("https://www.apexnc.org/DocumentCenter/View/54608", "https://www.apexnc.org/DocumentCenter/View/54608/2320-Ten-Ten-Rd-Development"),
    "fid:713": ("https://www.apexnc.org/DocumentCenter/View/54536", "https://www.apexnc.org/DocumentCenter/View/54536/The-Reserve-at-Westford-2026"),
    "fid:718": ("https://www.apexnc.org/DocumentCenter/View/55497", "https://www.apexnc.org/DocumentCenter/View/55497/Apex-Public-Safety-Campus"),
    "fid:720": ("https://www.apexnc.org/DocumentCenter/View/55508", "https://www.apexnc.org/DocumentCenter/View/55508/The-Reserve-at-Westford_Early-Grading"),
    "fid:721": ("https://www.apexnc.org/DocumentCenter/View/55848", "https://www.apexnc.org/DocumentCenter/View/55848/0-E-Williams---Atlantic-Union"),
    "fid:726": ("https://www.apexnc.org/DocumentCenter/View/55857", "https://www.apexnc.org/DocumentCenter/View/55857/Veridea-South-Industrial-2-Ph1"),
    "fid:733": ("https://www.apexnc.org/DocumentCenter/View/56177", "https://www.apexnc.org/DocumentCenter/View/56177/Apex-Gateway-Phase-2B2"),
}

# Reviewed town redirects from run 52155951733. Exact document numbers
# and PDF headers rechecked in 52191996440. Never follow arbitrary redirects.
def _reviewed():
    import json,re
    from pathlib import Path
    rows=json.loads(Path(__file__).with_name('apex-references.json').read_text())
    for row in rows:
        prefix='https://www.apexnc.org/DocumentCenter/View/'+row['id']
        if (not re.fullmatch(r'[0-9]+',row['id']) or not re.fullmatch(r'fid:[0-9]+',row['key'])
                or not re.fullmatch(re.escape(prefix)+r'(?:/[A-Za-z0-9_-]+)?',row['source'])
                or not re.fullmatch(re.escape(prefix)+r'/[A-Za-z0-9_-]+',row['target'])
                or row['key'] in REPAIRS):
            raise ValueError('Unexpected Apex reference')
        REPAIRS[row['key']]=(row['source'],row['target'])

_reviewed()

def preserve_links(projects):
    """Replace only the known obsolete URL for its exact project key."""
    count = 0
    for key, (original, replacement) in REPAIRS.items():
        row = projects.get(key)
        if isinstance(row, dict) and row.get("link") == original:
            row["link"] = replacement
            count += 1
    return count
