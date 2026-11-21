"""Split an ingredient line into quantity, unit, name and prep notes.

    "1 1/2 cups all-purpose flour, sifted"
    -> quantity 1.5, unit "cup", name "all-purpose flour", notes "sifted"

The approach is plain left-to-right parsing: read a number, then a unit,
then everything up to the first comma is the name and the rest are notes.
"""

import re

from .synonyms import canonical_name
from .units import canonical_unit, to_metric

UNICODE_FRACTIONS = {
    "½": 0.5, "⅓": 1 / 3, "⅔": 2 / 3, "¼": 0.25, "¾": 0.75,
    "⅕": 0.2, "⅖": 0.4, "⅗": 0.6, "⅘": 0.8, "⅙": 1 / 6, "⅚": 5 / 6,
    "⅛": 0.125, "⅜": 0.375, "⅝": 0.625, "⅞": 0.875,
}

# Words describing how the ingredient is prepared. They are moved out of
# the name into notes so "chopped onion" and "onion" match.
PREP_WORDS = {
    "chopped", "diced", "minced", "sliced", "grated", "shredded", "melted",
    "softened", "beaten", "peeled", "crushed", "cubed", "halved", "quartered",
    "sifted", "packed", "divided", "drained", "rinsed", "toasted",
    "finely", "roughly", "coarsely", "thinly", "freshly", "fresh", "room-temperature",
    "large", "medium", "small", "cold", "warm", "hot", "optional", "ripe",
}

NUMBER = r"(?:\d+\s+\d+/\d+|\d+/\d+|\d+\.\d+|\d+)"
QUANTITY_RE = re.compile(rf"^\s*({NUMBER})(?:\s*(?:-|to)\s*({NUMBER}))?\s*")


def parse_ingredient(line):
    original = line
    line = replace_unicode_fractions(line)

    quantity, line = read_quantity(line)

    # "1 (14 oz) can tomatoes": keep the size as a note.
    size_note = ""
    match = re.match(r"^\(([^)]*)\)\s*", line)
    if match:
        size_note = match.group(1)
        line = line[match.end():]

    unit, line = read_unit(line)

    # Optional "of" after the unit: "1 cup of milk".
    line = re.sub(r"^of\s+", "", line)

    name, notes = split_name_and_notes(line)
    if size_note:
        notes = [size_note] + notes

    metric_amount, metric_unit = to_metric(quantity, unit)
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


def replace_unicode_fractions(text):
    # "1½" -> "1 1/2"-style value; easiest is to write it out as a decimal.
    for symbol, value in UNICODE_FRACTIONS.items():
        text = re.sub(rf"(\d)\s*{symbol}", lambda m: str(int(m.group(1)) + value), text)
        text = text.replace(symbol, str(value))
    return text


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
    low = to_number(match.group(1))
    if match.group(2):  # a range like "2-3": use the middle
        low = (low + to_number(match.group(2))) / 2
    return round(low, 3), line[match.end():]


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


def split_name_and_notes(text):
    notes = []

    # Anything in parentheses is a note.
    for inner in re.findall(r"\(([^)]*)\)", text):
        notes.append(inner.strip())
    text = re.sub(r"\([^)]*\)", "", text)

    if "," in text:
        text, after = text.split(",", 1)
        notes.append(after.strip())

    for phrase in ("to taste", "for garnish", "for serving", "as needed"):
        if phrase in text.lower():
            text = re.sub(phrase, "", text, flags=re.IGNORECASE)
            notes.append(phrase)

    name_words = []
    for word in text.split():
        if word.lower() in PREP_WORDS:
            notes.append(word.lower())
        else:
            name_words.append(word)

    name = " ".join(name_words).strip(" ,-").lower()
    return name, [n for n in notes if n]
