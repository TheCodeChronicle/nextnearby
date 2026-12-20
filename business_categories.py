"""Conservative discovery tags from explicit commercial project titles.
Tags describe project evidence, not tenant confirmation or opening status.
"""
import re
from business_names import normalize, PATTERNS

CATEGORIES = {
    "restaurants":"Restaurants",
    "coffee":"Coffee & bakeries",
    "grocery":"Grocery",
    "retail":"Retail & shopping",
    "health":"Healthcare",
    "fitness":"Fitness",
    "entertainment":"Entertainment",
    "auto":"Automotive",
    "hotels":"Hotels",
    "services":"Local services",
    "industrial":"Industrial & offices",
    "unclassified":"Other / unspecified commercial",
}
BRANDS = {
    "restaurants":("Chick-fil-A","Cook Out","Bojangles","Popeyes","McDonald's","Taco Bell","Chipotle","CAVA","Jersey Mike's","Five Guys","Raising Cane's","Shake Shack","Culver's","Whataburger","Biscuitville","First Watch","Texas Roadhouse","Olive Garden","Panda Express"),
    "coffee":("Starbucks","Dunkin'","Dutch Bros","7 Brew","Panera Bread"),
    "grocery":("Trader Joe's","Wegmans","Publix","Harris Teeter","Food Lion","Whole Foods Market","ALDI","Lidl"),
    "retail":("Costco","Walmart","Target","Home Depot","Lowe's Home Improvement","PetSmart","Petco","Dollar General","Dollar Tree","Ross Dress for Less","TJ Maxx","Burlington","Hobby Lobby"),
    "health":("CVS Pharmacy","Walgreens"),
    "fitness":("Planet Fitness","Crunch Fitness"),
}
TERMS = {
    "restaurants":r"\b(?:restaurant|pizzeria|fast food|taco shop|food hall|burger king|primos pizza|alpaca chicken|slim chickens|guthrie's chicken|wendy's|jim n' nick's bbq)\b",
    "coffee":r"\b(?:scooter's coffee|7brew|coffee shop|coffeehouse|coffee bar|bakery|cafe|café)\b",
    "grocery":r"\b(?:grocery (?:store|renovations)|supermarket|food market)\b",
    "retail":r"\b(?:retail|convenience store|shopping cent(?:er|re)|shopping plaza)\b",
    "health":r"\b(?:urgent care|primary care|family medicine|long term care|medical campus|medical office|medical cent(?:er|re)|clinic|hospital|dental office|pharmacy)\b",
    "fitness":r"\b(?:gym|fitness cent(?:er|re)|fitness studio)\b",
    "entertainment":r"\b(?:sports & entertainment district|movie theater|cinema|bowling alley|amusement park|family entertainment)\b",
    "auto":r"\b(?:chapel hill tire|car wash|auto repair|automotive repair|car dealership|auto dealership)\b",
    "hotels":r"\b(?:hotel|motel)\b",
    "services":r"\b(?:daycare|day care|child care|childcare|barbershop|hair salon|salon suites|bank of america|(?:chase|pnc|fifth third|atlantic union|first horizon|huntington|southern first) bank|dry clean(?:er|ing))\b",
    "industrial":r"\b(?:warehouse|industrial (?:park|flex)|light industrial|self[- ]storage|manufacturing|office (?:building|tower|bldg))\b",
}

# Only match these names on individual directory listings. A business name
# in a road or development title is insufficient to identify its tenants.
LISTING_NAMES = {
    "restaurants": ("Potbelly Sandwich Shop", "The Toasted Yolk", "Chicken Salad Chick",
                    "Kiichi Ramen", "Alpaca Chicken", "Mezeh Mediterranean Grill",
                    "Firebirds Wood Fired Grill", "Super Chix", "Little Caesars",
                    "Flying Biscuit Cafe", "LongHorn Steakhouse", "Pineapple Sol"),
    "coffee": ("Paris Baguette", "Nothing Bundt Cakes"),
    "grocery": ("Lowes Foods", "Spices Hut Indian Grocery", "Sprouts Farmers Market"),
    "retail": ("Target", "Burlington", "Five Below", "Academy Sports + Outdoors",
               "BJ's Wholesale Club", "Ulta Beauty", "7-Eleven", "Circle K"),
    "health": ("Wells Family Dentistry", "Fresenius Kidney Center", "Aspen Dental",
               "Wake Radiology", "New View EyeCare", "WakeMed Fuquay-Varina Healthplex",
               "Duke Health — phase-two facility", "New Beginning Healthcare"),
    "auto": ("Chapel Hill Tire", "Paradise Towing"),
    "services": ("Kiddie Academy", "Avalon Nails", "Chase Bank", "PNC Bank",
                 "Fifth Third Bank", "First Horizon Bank", "Atlantic Union Bank"),
    "fitness": ("Club Pilates",),
    "hotels": ("Tru by Hilton",),
}
LISTING_TAG = {normalize(name): key for key, names in LISTING_NAMES.items() for name in names}


def listing_tags(listing):
    inferred = tags(listing, "business")
    category = LISTING_TAG.get(normalize(listing.get("name")).strip())
    if category:
        return list(dict.fromkeys([category] + [key for key in inferred if key != "unclassified"]))
    return inferred


def tags(project, group):
    if group != "business":
        return []
    title = normalize(project.get("name"))
    result = []
    for key in CATEGORIES:
        if key == "unclassified":
            continue
        if any(PATTERNS[brand].search(title) for brand in BRANDS.get(key, ())) or (key in TERMS and re.search(TERMS[key],title)):
            result.append(key)
    return result or ["unclassified"]
