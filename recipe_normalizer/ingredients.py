"""Split an ingredient line into quantity, unit, name and prep notes.

    "1 1/2 cups all-purpose flour, sifted"
    -> quantity 1.5, unit "cup", name "all-purpose flour", notes "sifted"

The approach is plain left-to-right parsing: read a number, then a unit,
then everything up to the first comma is the name and the rest are notes.
"""

import re
from fractions import Fraction

from .synonyms import canonical_name
from .units import canonical_unit, to_metric

UNICODE_FRACTIONS = {
    "½": 0.5, "⅓": 1 / 3, "⅔": 2 / 3, "¼": 0.25, "¾": 0.75,
    "⅕": 0.2, "⅖": 0.4, "⅗": 0.6, "⅘": 0.8, "⅙": 1 / 6, "⅚": 5 / 6,
    "⅛": 0.125, "⅜": 0.375, "⅝": 0.625, "⅞": 0.875,
}

# "a pinch of salt", "two eggs", "half an onion"
NUMBER_WORDS = {
    "a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "dozen": 12, "half": 0.5,
}

# Words describing how the ingredient is prepared. They are moved out of
# the name into notes so "chopped onion" and "onion" match.
PREP_WORDS = {
    "chopped", "diced", "minced", "sliced", "grated", "shredded", "melted",
    "softened", "beaten", "peeled", "crushed", "cubed", "halved", "quartered",
    "sifted", "packed", "divided", "drained", "rinsed", "toasted", "julienned",
    "trimmed", "seeded", "deveined", "pitted", "zested", "juiced", "mashed",
    "finely", "roughly", "coarsely", "thinly", "freshly", "fresh", "room-temperature",
    "large", "medium", "small", "cold", "warm", "hot", "optional", "ripe",
    "heaping", "level", "scant", "lightly", "boiling",
}

# Words that describe an amount and can sit before the unit: "2 heaping tbsp".
AMOUNT_WORDS = {"heaping", "heaped", "level", "scant", "generous", "small", "large", "few", "good"}

NOTE_PHRASES = ("to taste", "for garnish", "for serving", "as needed", "for greasing",
                "for dusting", "at room temperature", "plus more")

NUMBER = r"(?:\d+\s+\d+/\d+|\d+/\d+|\d+\.\d+|\d+)"
QUANTITY_RE = re.compile(rf"^\s*({NUMBER})(?:\s*(?:-|–|to)\s*({NUMBER}))?\s*")
EXTRA_RE = re.compile(rf"^(?:plus|\+)\s*({NUMBER})\s+(\S+)\s*")


def parse_ingredient(line):
    original = line
    line = prepare(line)

    # Everything in parentheses is a note: "1 (14 oz) can tomatoes",
    # "2 cloves garlic ((minced))". Taking it out first keeps the rest simple.
    line, notes = take_out_parentheses(line)

    quantity, line = read_quantity(line)
    # "half a cup" -> after reading "half", drop the "a".
    line = re.sub(r"^an?\s+", "", line)

    # Sizes: "1 15-ounce can", "2 14 ounce cans", "one 9-inch pie crust".
    match = re.match(r"^(\d+(?:\.\d+)?[- ](?:ounce|oz|inch|in|gram|g|pound|lb)s?)\b\.?\s*", line)
    if match:
        notes.append(match.group(1))
        line = line[match.end():]

    # A word describing the amount before the unit: "2 heaping Tbsp", "few dashes".
    words = line.split(" ", 2)
    if len(words) > 1 and words[0].lower() in AMOUNT_WORDS and canonical_unit(words[1]):
        notes.append(words[0].lower())
        line = line.split(" ", 1)[1]

    unit, line = read_unit(line)
    metric_amount, metric_unit = to_metric(quantity, unit)

    # The same amount in a second unit: "4 tbsp /70g sugar", "200g / 7 oz potato".
    match = re.match(rf"^/\s*({NUMBER})\s*([a-zA-Z.]+)\s+", line)
    if match and canonical_unit(match.group(2)):
        notes.append(f"{match.group(1)} {match.group(2)}")
        line = line[match.end():]

    # "1 cup plus 2 tablespoons flour": add the extra amount if the units
    # convert to the same thing, and keep the words as a note either way.
    match = EXTRA_RE.match(line)
    if match and canonical_unit(match.group(2)):
        extra_unit = canonical_unit(match.group(2))
        extra_amount, extra_metric_unit = to_metric(to_number(match.group(1)), extra_unit)
        if metric_unit is not None and extra_metric_unit == metric_unit and metric_unit in ("ml", "g"):
            metric_amount = round(metric_amount + extra_amount, 1)
        notes.append(f"plus {match.group(1)} {match.group(2)}")
        line = line[match.end():]

    # Optional "of" after the unit: "1 cup of milk".
    line = re.sub(r"^of\s+", "", line)

    name, more_notes = split_name_and_notes(line)
    notes += more_notes

    # Unit written after the name: "1 garlic clove", "4 garlic cloves minced".
    match = re.fullmatch(r"(.+) cloves?", name)
    if unit is None and match:
        unit, name = "clove", match.group(1)
    # "2 cloves" with nothing after it is the spice, not a unit.
    if unit and not name:
        name = original.split()[-1].lower()
        unit = None
        metric_amount, metric_unit = quantity, None

    return {
        "original": original,
        "quantity": quantity,
        "unit": unit,
        "name": name,
        "canonical_name": canonical_name(name),
        "notes": ", ".join(notes),
        "metric_quantity": metric_amount,
        "metric_unit": metric_unit,
    }


def prepare(line):
    line = " ".join(line.split())
    # Drop list bullets like "- " or "• ".
    line = re.sub(r"^[-*•▢]\s*", "", line)
    # "1½" or "1 ½" -> "1.5"
    for symbol, value in UNICODE_FRACTIONS.items():
        line = re.sub(rf"(\d)\s*{symbol}", lambda m: str(int(m.group(1)) + value), line)
        line = line.replace(symbol, str(value))
    # "1-1/2" -> "1 1/2"
    line = re.sub(r"(\d)-(\d+/\d+)", r"\1 \2", line)
    # "one" / "a" -> a digit, only at the start of the line.
    words = line.split(" ", 1)
    if words and words[0].lower() in NUMBER_WORDS and len(words) == 2:
        line = f"{NUMBER_WORDS[words[0].lower()]} {words[1]}"
    return line


def to_number(text):
    text = text.strip()
    if " " in text:  # mixed number "1 1/2"
        whole, fraction = text.split()
        return int(whole) + to_number(fraction)
    if "/" in text:
        top, bottom = text.split("/")
        return int(top) / int(bottom)
    return float(text)


def read_quantity(line):
    match = QUANTITY_RE.match(line)
    if not match:
        return None, line.strip()
    amount = to_number(match.group(1))
    if match.group(2):  # a range like "2-3": use the middle
        amount = (amount + to_number(match.group(2))) / 2
    return round(amount, 3), line[match.end():]


def read_unit(line):
    # Try two-word units ("fl oz") before one-word units.
    words = line.split()
    if len(words) >= 2:
        unit = canonical_unit(f"{words[0]} {words[1]}")
        if unit:
            return unit, " ".join(words[2:])
    if words:
        unit = canonical_unit(words[0])
        if unit:
            return unit, " ".join(words[1:])
    return None, line


def take_out_parentheses(line):
    """Remove top-level (...) groups, nested ones included, and return them as notes."""
    kept, notes = "", []
    depth, current = 0, ""
    for char in line:
        if char == "(":
            if depth > 0:
                current += char
            depth += 1
        elif char == ")" and depth > 0:
            depth -= 1
            if depth == 0:
                notes.append(current)
                current = ""
            else:
                current += char
        elif depth > 0:
            current += char
        else:
            kept += char
    if current:  # a "(" that was never closed
        notes.append(current)
    return " ".join(kept.split()), [n for n in map(clean_note, notes) if n]


def clean_note(note):
    """'(optional)' -> 'optional', ', minced' -> 'minced'."""
    note = note.strip(" -,")
    while note.startswith("(") and note.endswith(")"):
        note = note[1:-1].strip(" -,")
    return note


def split_name_and_notes(text):
    notes = []

    # "for topping", "plus extra for the tin": the rest of the line is a note.
    match = re.search(r"\s+(?:for|plus)\s+.*$", text)
    if match:
        notes.append(match.group(0).strip())
        text = text[:match.start()]

    if "," in text:
        text, after = text.split(",", 1)
        notes.append(after.strip())

    for phrase in NOTE_PHRASES:
        if phrase in text.lower():
            text = re.sub(phrase, "", text, flags=re.IGNORECASE)
            notes.append(phrase)

    # "butter or margarine": the first choice is the ingredient.
    match = re.search(r"\s+or\s+", text)
    if match:
        notes.append("or " + text[match.end():].strip())
        text = text[:match.start()]

    name_words = []
    for word in text.split():
        if word.lower() in PREP_WORDS:
            notes.append(word.lower())
        else:
            name_words.append(word)

    # Drop "and" / "then" left dangling by removed prep words ("carrot peeled and diced").
    while name_words and name_words[-1].lower() in ("and", "then", "or"):
        name_words.pop()
    name = " ".join(name_words).strip(" ,-").lower()
    return name, [n for n in notes if n]


# ---------- scaling and display ----------

def scale(parsed, factor):
    """Return a copy of a parsed ingredient with its amounts multiplied."""
    scaled = dict(parsed)
    if parsed["quantity"] is not None:
        scaled["quantity"] = round(parsed["quantity"] * factor, 3)
    if isinstance(parsed["metric_quantity"], (int, float)):
        scaled["metric_quantity"] = round(parsed["metric_quantity"] * factor, 1)
    return scaled


def format_quantity(amount):
    """1.5 -> "1 1/2", 0.333 -> "1/3", 2.0 -> "2"."""
    if amount is None:
        return ""
    fraction = Fraction(amount).limit_denominator(8)
    whole, rest = divmod(fraction.numerator, fraction.denominator)
    if rest == 0:
        return str(whole)
    part = f"{rest}/{fraction.denominator}"
    return f"{whole} {part}" if whole else part
