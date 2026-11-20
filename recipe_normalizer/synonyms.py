"""Ingredient synonyms.

Each canonical name lists the other names people use for it, so a pantry
with "green onions" matches a recipe that calls for "scallions". The list
is written by hand; add to it as new recipes turn up gaps.
"""

SYNONYMS = {
    "green onion": ["scallion", "scallions", "green onions", "spring onion", "spring onions"],
    "cilantro": ["coriander leaves", "fresh coriander", "chinese parsley"],
    "bell pepper": ["bell peppers", "sweet pepper", "capsicum", "red bell pepper", "green bell pepper"],
    "zucchini": ["courgette", "zucchinis", "courgettes"],
    "eggplant": ["aubergine", "eggplants"],
    "chickpea": ["chickpeas", "garbanzo bean", "garbanzo beans"],
    "all-purpose flour": ["flour", "plain flour", "ap flour", "all purpose flour"],
    "powdered sugar": ["confectioners sugar", "confectioners' sugar", "icing sugar"],
    "granulated sugar": ["sugar", "white sugar", "caster sugar"],
    "brown sugar": ["light brown sugar", "dark brown sugar"],
    "baking soda": ["bicarbonate of soda", "bicarb"],
    "heavy cream": ["heavy whipping cream", "double cream", "whipping cream"],
    "butter": ["unsalted butter", "salted butter"],
    "egg": ["eggs"],
    "garlic": ["garlic clove", "garlic cloves"],
    "onion": ["onions", "yellow onion", "white onion"],
    "tomato": ["tomatoes", "roma tomatoes"],
    "potato": ["potatoes"],
    "shrimp": ["prawn", "prawns"],
    "ground beef": ["minced beef", "beef mince"],
    "arugula": ["rocket"],
    "cornstarch": ["corn starch", "cornflour"],
    "salt": ["kosher salt", "sea salt", "table salt"],
    "black pepper": ["pepper", "ground black pepper"],
    "milk": ["whole milk", "2% milk"],
    "vanilla extract": ["vanilla", "pure vanilla extract"],
    "olive oil": ["extra virgin olive oil", "extra-virgin olive oil"],
    "vegetable oil": ["canola oil", "neutral oil"],
}

# Reverse lookup: any name -> canonical name.
NAME_TO_CANONICAL = {}
for canonical, others in SYNONYMS.items():
    NAME_TO_CANONICAL[canonical] = canonical
    for other in others:
        NAME_TO_CANONICAL[other] = canonical


def canonical_name(name):
    name = name.lower().strip()
    if name in NAME_TO_CANONICAL:
        return NAME_TO_CANONICAL[name]
    # Simple plural fallback: "carrots" -> "carrot".
    if name.endswith("s") and name[:-1] in NAME_TO_CANONICAL:
        return NAME_TO_CANONICAL[name[:-1]]
    if name.endswith("s") and not name.endswith("ss"):
        return name[:-1]
    return name
