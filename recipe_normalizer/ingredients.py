import re
from fractions import Fraction

from .synonyms import canonical_name

UNITS = {
    "teaspoon": ["teaspoon", "teaspoons", "tsp", "tsps", "t"],
    "tablespoon": ["tablespoon", "tablespoons", "tbsp", "tbsps", "tbs", "tbl", "T"],
    "cup": ["cup", "cups", "c"],
    "fluid ounce": ["fluid ounce", "fluid ounces", "fl oz", "fl. oz"],
    "pint": ["pint", "pints", "pt"],
    "quart": ["quart", "quarts", "qt"],
    "gallon": ["gallon", "gallons", "gal"],
    "milliliter": ["milliliter", "milliliters", "millilitre", "millilitres", "ml"],
    "liter": ["liter", "liters", "litre", "litres", "l"],
    "gram": ["gram", "grams", "g"],
    "kilogram": ["kilogram", "kilograms", "kg"],
    "ounce": ["ounce", "ounces", "oz"],
    "pound": ["pound", "pounds", "lb", "lbs"],
    "pinch": ["pinch", "pinches"],
    "dash": ["dash", "dashes"],
    "clove": ["clove", "cloves"],
    "can": ["can", "cans"],
    "stick": ["stick", "sticks"],
    "slice": ["slice", "slices"],
    "package": ["package", "packages", "pkg"],
    "tin": ["tin", "tins"],
    "jar": ["jar", "jars"],
    "bottle": ["bottle", "bottles"],
    "bag": ["bag", "bags"],
    "bunch": ["bunch", "bunches", "bundle", "bundles"],
    "container": ["container", "containers", "tub", "tubs"],
    "drizzle": ["drizzle"],
    "splash": ["splash", "splashes"],
    "head": ["head", "heads"],
    "sprig": ["sprig", "sprigs"],
    "handful": ["handful", "handfuls"],
    "drop": ["drop", "drops"],
    "piece": ["piece", "pieces"],
}

# T = tbsp, t = tsp (case sensitive)
UNIT_MAP = {}
for canon, names in UNITS.items():
    for n in names:
        k = n if n in ("T", "t") else n.lower()
        UNIT_MAP[k] = canon

TO_ML = {
    "teaspoon": 4.929, "tablespoon": 14.787, "cup": 236.588,
    "fluid ounce": 29.574, "pint": 473.176, "quart": 946.353,
    "gallon": 3785.41, "milliliter": 1.0, "liter": 1000.0,
}

TO_G = {"gram": 1.0, "kilogram": 1000.0, "ounce": 28.3495, "pound": 453.592}

FRACS = {
    "½": 0.5, "⅓": 1 / 3, "⅔": 2 / 3, "¼": 0.25, "¾": 0.75,
    "⅕": 0.2, "⅖": 0.4, "⅗": 0.6, "⅘": 0.8, "⅙": 1 / 6, "⅚": 5 / 6,
    "⅛": 0.125, "⅜": 0.375, "⅝": 0.625, "⅞": 0.875,
}

WORD_NUMS = {
    "a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "dozen": 12, "half": 0.5,
}

PREP_WORDS = {
    "chopped", "diced", "minced", "sliced", "grated", "shredded", "melted",
    "softened", "beaten", "peeled", "crushed", "cubed", "halved", "quartered",
    "sifted", "packed", "divided", "drained", "rinsed", "toasted", "julienned",
    "trimmed", "seeded", "deveined", "pitted", "zested", "juiced", "mashed",
    "finely", "roughly", "coarsely", "thinly", "freshly", "fresh", "room-temperature",
    "large", "medium", "small", "cold", "warm", "hot", "optional", "ripe",
    "heaping", "level", "scant", "lightly", "boiling",
}

AMOUNT_WORDS = {"heaping", "heaped", "level", "scant", "generous", "small", "large", "few", "good"}

PHRASES = (
    "to taste", "for garnish", "for serving", "as needed",
    "for greasing", "for dusting", "at room temperature", "plus more",
)

NUM_PAT = r"(?:\d+\s+\d+/\d+|\d+/\d+|\d+\.\d+|\d+)"
QTY_RE = re.compile(rf"^\s*({NUM_PAT})(?:\s*(?:-|–|to)\s*({NUM_PAT}))?\s*")
PLUS_RE = re.compile(rf"^(?:plus|\+)\s*({NUM_PAT})\s+(\S+)\s*")


def get_unit(w):
    w = w.strip().rstrip(".")
    if w in ("T", "t"):
        return UNIT_MAP[w]
    return UNIT_MAP.get(w.lower())


def to_metric(qty, unit):
    if qty is None or unit is None:
        return qty, unit
    if unit in TO_ML:
        return round(qty * TO_ML[unit], 1), "ml"
    if unit in TO_G:
        return round(qty * TO_G[unit], 1), "g"
    return qty, unit


def parse_num(s):
    s = s.strip()
    if " " in s:
        whole, frac = s.split()
        return int(whole) + parse_num(frac)
    if "/" in s:
        a, b = s.split("/")
        return int(a) / int(b)
    return float(s)


def clean_line(line):
    line = " ".join(line.split())
    line = re.sub(r"^[-*•▢]\s*", "", line)
    for sym, val in FRACS.items():
        line = re.sub(rf"(\d)\s*{sym}", lambda m: str(int(m.group(1)) + val), line)
        line = line.replace(sym, str(val))
    line = re.sub(r"(\d)-(\d+/\d+)", r"\1 \2", line)
    parts = line.split(" ", 1)
    if len(parts) == 2 and parts[0].lower() in WORD_NUMS:
        line = f"{WORD_NUMS[parts[0].lower()]} {parts[1]}"
    return line


def strip_parens(line):
    # extract top-level (...) groups, including nested parens like ((minced))
    kept = ""
    notes = []
    depth = 0
    buf = ""
    for ch in line:
        if ch == "(":
            if depth > 0:
                buf += ch
            depth += 1
        elif ch == ")" and depth > 0:
            depth -= 1
            if depth == 0:
                notes.append(buf)
                buf = ""
            else:
                buf += ch
        elif depth > 0:
            buf += ch
        else:
            kept += ch
    if buf:
        notes.append(buf)

    cleaned = []
    for n in notes:
        n = n.strip(" -,")
        while n.startswith("(") and n.endswith(")"):
            n = n[1:-1].strip(" -,")
        if n:
            cleaned.append(n)
    return " ".join(kept.split()), cleaned


def parse_ingredient(line):
    orig = line
    line = clean_line(line)
    line, notes = strip_parens(line)

    # read quantity (or range like 2-3)
    qty = None
    m = QTY_RE.match(line)
    if m:
        qty = parse_num(m.group(1))
        if m.group(2):
            qty = (qty + parse_num(m.group(2))) / 2
        qty = round(qty, 3)
        line = line[m.end():]
    else:
        line = line.strip()

    line = re.sub(r"^an?\s+", "", line)

    # package size like 15-ounce or 14 ounce
    m = re.match(r"^(\d+(?:\.\d+)?[- ](?:ounce|oz|inch|in|gram|g|pound|lb)s?)\b\.?\s*", line)
    if m:
        notes.append(m.group(1))
        line = line[m.end():]

    # modifier before unit like "2 heaping Tbsp"
    w_parts = line.split(" ", 2)
    if len(w_parts) > 1 and w_parts[0].lower() in AMOUNT_WORDS and get_unit(w_parts[1]):
        notes.append(w_parts[0].lower())
        line = line.split(" ", 1)[1]

    # read unit (check 2-word units like "fl oz" first)
    unit = None
    words = line.split()
    if len(words) >= 2 and get_unit(f"{words[0]} {words[1]}"):
        unit = get_unit(f"{words[0]} {words[1]}")
        line = " ".join(words[2:])
    elif words and get_unit(words[0]):
        unit = get_unit(words[0])
        line = " ".join(words[1:])

    metric_qty, metric_unit = to_metric(qty, unit)

    # dual unit like "4 tbsp /70g sugar"
    m = re.match(rf"^/\s*({NUM_PAT})\s*([a-zA-Z.]+)\s+", line)
    if m and get_unit(m.group(2)):
        notes.append(f"{m.group(1)} {m.group(2)}")
        line = line[m.end():]

    # handle "1 cup plus 2 tbsp flour"
    m = PLUS_RE.match(line)
    if m and get_unit(m.group(2)):
        extra_u = get_unit(m.group(2))
        extra_q, extra_mu = to_metric(parse_num(m.group(1)), extra_u)
        if metric_unit in ("ml", "g") and extra_mu == metric_unit:
            metric_qty = round(metric_qty + extra_q, 1)
        notes.append(f"plus {m.group(1)} {m.group(2)}")
        line = line[m.end():]

    line = re.sub(r"^of\s+", "", line)

    m = re.search(r"\s+(?:for|plus)\s+.*$", line)
    if m:
        notes.append(m.group(0).strip())
        line = line[:m.start()]

    if "," in line:
        line, after = line.split(",", 1)
        notes.append(after.strip())

    for p in PHRASES:
        if p in line.lower():
            line = re.sub(p, "", line, flags=re.IGNORECASE)
            notes.append(p)

    m = re.search(r"\s+or\s+", line)
    if m:
        notes.append("or " + line[m.end():].strip())
        line = line[:m.start()]

    name_words = []
    for w in line.split():
        if w.lower() in PREP_WORDS:
            notes.append(w.lower())
        else:
            name_words.append(w)

    while name_words and name_words[-1].lower() in ("and", "then", "or"):
        name_words.pop()

    name = " ".join(name_words).strip(" ,-").lower()

    # e.g. "1 garlic clove" vs "2 cloves" (spice)
    m = re.fullmatch(r"(.+) cloves?", name)
    if unit is None and m:
        unit = "clove"
        name = m.group(1)
    if unit and not name:
        name = orig.split()[-1].lower()
        unit = None
        metric_qty, metric_unit = qty, None

    notes = [n for n in notes if n]

    return {
        "original": orig,
        "quantity": qty,
        "unit": unit,
        "name": name,
        "canonical_name": canonical_name(name),
        "notes": ", ".join(notes),
        "metric_quantity": metric_qty,
        "metric_unit": metric_unit,
    }


def scale(parsed, factor):
    res = dict(parsed)
    if parsed["quantity"] is not None:
        res["quantity"] = round(parsed["quantity"] * factor, 3)
    if isinstance(parsed["metric_quantity"], (int, float)):
        res["metric_quantity"] = round(parsed["metric_quantity"] * factor, 1)
    return res


def format_quantity(amt):
    if amt is None:
        return ""
    frac = Fraction(amt).limit_denominator(8)
    whole, rem = divmod(frac.numerator, frac.denominator)
    if rem == 0:
        return str(whole)
    s = f"{rem}/{frac.denominator}"
    return f"{whole} {s}" if whole else s
