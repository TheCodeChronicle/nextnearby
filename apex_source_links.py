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

def preserve_links(projects):
    """Replace only the known obsolete URL for its exact project key."""
    count = 0
    for key, (original, replacement) in REPAIRS.items():
        row = projects.get(key)
        if isinstance(row, dict) and row.get("link") == original:
            row["link"] = replacement
            count += 1
    return count
