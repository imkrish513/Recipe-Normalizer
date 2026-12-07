"""Unit names and conversions.

Every spelling of a unit maps to one canonical name. Volume units convert
to millilitres and weight units to grams so recipes can be compared.
"""

UNIT_ALIASES = {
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

# Lookup table: written form -> canonical unit. "T" (tablespoon) and "t"
# (teaspoon) are case sensitive, everything else is matched lowercase.
LOOKUP = {}
for canonical, spellings in UNIT_ALIASES.items():
    for spelling in spellings:
        key = spelling if spelling in ("T", "t") else spelling.lower()
        LOOKUP[key] = canonical

TO_ML = {
    "teaspoon": 4.929,
    "tablespoon": 14.787,
    "cup": 236.588,
    "fluid ounce": 29.574,
    "pint": 473.176,
    "quart": 946.353,
    "gallon": 3785.41,
    "milliliter": 1.0,
    "liter": 1000.0,
}

TO_GRAMS = {
    "gram": 1.0,
    "kilogram": 1000.0,
    "ounce": 28.3495,
    "pound": 453.592,
}


def canonical_unit(word):
    """Return the canonical unit for a written unit, or None if it isn't one."""
    word = word.strip().rstrip(".")
    if word in ("T", "t"):
        return LOOKUP[word]
    return LOOKUP.get(word.lower())


def to_metric(quantity, unit):
    """Convert to (amount, "ml") or (amount, "g"). Other units come back unchanged."""
    if quantity is None or unit is None:
        return quantity, unit
    if unit in TO_ML:
        return round(quantity * TO_ML[unit], 1), "ml"
    if unit in TO_GRAMS:
        return round(quantity * TO_GRAMS[unit], 1), "g"
    return quantity, unit
