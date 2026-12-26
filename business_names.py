"""Conservative brand mentions, not a business-opening classifier."""
import re

# Explicit, curated aliases; ambiguous single-word brands deliberately omitted.
ALIASES = {
    "Chick-fil-A": ("chick-fil-a", "chick fil a"),
    "Trader Joe's": ("trader joe's", "trader joes"),
    "Wegmans": ("wegmans",),
    "Publix": ("publix",),
    "Harris Teeter": ("harris teeter",),
    "Food Lion": ("food lion",),
    "Whole Foods Market": ("whole foods market", "whole foods"),
    "ALDI": ("aldi",),
    "Lidl": ("lidl",),
    "Costco": ("costco",),
    "Walmart": ("walmart",),
    "Target": ("target store", "target retail"),
    "Home Depot": ("home depot",),
    "Lowe's Home Improvement": ("lowe's home improvement", "lowes home improvement"),
    "Starbucks": ("starbucks", "stuarbucks"),
    "Dunkin'": ("dunkin donuts", "dunkin'"),
    "Dutch Bros": ("dutch bros",),
    "7 Brew": ("7 brew",),
    "Cook Out": ("cook out restaurant", "cook out drive thru"),
    "Bojangles": ("bojangles",),
    "Popeyes": ("popeyes",),
    "McDonald's": ("mcdonald's", "mcdonalds"),
    "Taco Bell": ("taco bell",),
    "Chipotle": ("chipotle",),
    "CAVA": ("cava restaurant", "cava mediterranean"),
    "Panera Bread": ("panera bread",),
    "Jersey Mike's": ("jersey mike's", "jersey mikes"),
    "Five Guys": ("five guys",),
    "Raising Cane's": ("raising cane's", "raising canes"),
    "Shake Shack": ("shake shack",),
    "Culver's": ("culver's", "culvers"),
    "Whataburger": ("whataburger",),
    "Biscuitville": ("biscuitville",),
    "First Watch": ("first watch restaurant", "first watch cafe"),
    "Texas Roadhouse": ("texas roadhouse",),
    "Olive Garden": ("olive garden",),
    "Panda Express": ("panda express",),
    "Planet Fitness": ("planet fitness",),
    "Crunch Fitness": ("crunch fitness",),
    "PetSmart": ("petsmart",),
    "Petco": ("petco",),
    "CVS Pharmacy": ("cvs pharmacy",),
    "Walgreens": ("walgreens",),
    "Dollar General": ("dollar general",),
    "Dollar Tree": ("dollar tree",),
    "Ross Dress for Less": ("ross dress for less",),
    "TJ Maxx": ("tj maxx", "t.j. maxx"),
    "Burlington": ("burlington store", "burlington coat factory"),
    "Hobby Lobby": ("hobby lobby",),
}
def normalize(text):
    return str(text or "").lower().replace("’", "'").replace("–", "-").replace("—", "-")

PATTERNS = {
    name: re.compile(r"(?<!\w)(?:"+"|".join(re.escape(a) for a in aliases)+r")(?!\w)")
    for name, aliases in ALIASES.items()
}

def mentions(record):
    """Return names explicitly mentioned in commercial project evidence only."""
    if record.get("group") != "business":
        return []
    fields = [normalize(record.get(k)) for k in ("name","description")]
    return sorted(name for name,pat in PATTERNS.items() if any(pat.search(v) for v in fields))

def title_mentions(record):
    """A title match is stronger than a description mention, but not confirmation."""
    if record.get("group") != "business":
        return []
    title = normalize(record.get("name"))
    return sorted(name for name,pat in PATTERNS.items() if pat.search(title))
