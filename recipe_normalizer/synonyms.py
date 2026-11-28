"""Ingredient synonyms.

Each canonical name lists the other names people use for it, so a pantry
with "green onions" matches a recipe that calls for "scallions". The list
is written by hand; add to it as new recipes turn up gaps.
"""

import unicodedata

SYNONYMS = {
    # produce
    "green onion": ["scallion", "scallions", "green onions", "spring onion", "spring onions"],
    "onion": ["onions", "yellow onion", "white onion", "brown onion", "sweet onion"],
    "red onion": ["red onions", "purple onion"],
    "garlic": ["garlic clove", "garlic cloves", "clove garlic", "cloves garlic"],
    "cilantro": ["coriander leaves", "fresh coriander", "chinese parsley", "coriander leaf"],
    "parsley": ["flat-leaf parsley", "italian parsley", "curly parsley"],
    "bell pepper": ["bell peppers", "sweet pepper", "capsicum", "red bell pepper",
                    "green bell pepper", "yellow bell pepper"],
    "jalapeno": ["jalapeno pepper", "jalapeno peppers", "jalapenos"],
    "chili flakes": ["red pepper flakes", "crushed red pepper", "chilli flakes"],
    "zucchini": ["courgette", "zucchinis", "courgettes"],
    "eggplant": ["aubergine", "eggplants"],
    "arugula": ["rocket", "roquette"],
    "tomato": ["tomatoes", "roma tomatoes", "roma tomato", "plum tomatoes"],
    "cherry tomato": ["cherry tomatoes", "grape tomatoes"],
    "potato": ["potatoes", "russet potatoes", "yukon gold potatoes"],
    "sweet potato": ["sweet potatoes", "yam", "yams"],
    "lemon juice": ["juice of 1 lemon", "fresh lemon juice"],
    "lime juice": ["fresh lime juice"],
    "corn": ["sweetcorn", "corn kernels"],
    "snow pea": ["snow peas", "mangetout"],
    "romaine": ["romaine lettuce", "cos lettuce"],
    "spinach": ["baby spinach"],
    "broccoli": ["broccoli florets", "broccoli floret", "broccoli crowns"],
    "oregano": ["dried oregano", "fresh oregano"],
    "basil": ["fresh basil", "basil leaves"],
    # legumes and grains
    "chickpea": ["chickpeas", "garbanzo bean", "garbanzo beans"],
    "black bean": ["black beans"],
    "rice": ["white rice", "long-grain rice", "long grain rice"],
    "pasta": ["spaghetti", "penne", "rigatoni", "fusilli"],
    "breadcrumbs": ["bread crumbs", "panko", "panko breadcrumbs"],
    "rolled oats": ["oats", "old-fashioned oats", "porridge oats"],
    # baking
    "all-purpose flour": ["flour", "plain flour", "ap flour", "all purpose flour", "white flour"],
    "powdered sugar": ["confectioners sugar", "confectioners' sugar", "icing sugar"],
    "granulated sugar": ["sugar", "white sugar", "caster sugar", "superfine sugar"],
    "brown sugar": ["light brown sugar", "dark brown sugar"],
    "baking soda": ["bicarbonate of soda", "bicarb", "bicarb soda"],
    "baking powder": [],
    "cornstarch": ["corn starch", "cornflour"],
    "vanilla extract": ["vanilla", "pure vanilla extract", "vanilla essence"],
    "chocolate chips": ["chocolate chip", "semisweet chocolate chips", "semi-sweet chocolate chips"],
    "cocoa powder": ["unsweetened cocoa powder", "cocoa"],
    "yeast": ["active dry yeast", "instant yeast", "dry yeast"],
    # dairy and eggs
    "butter": ["unsalted butter", "salted butter"],
    "egg": ["eggs", "large egg", "egg yolk", "egg yolks"],
    "milk": ["whole milk", "2% milk", "skim milk"],
    "heavy cream": ["heavy whipping cream", "double cream", "whipping cream"],
    "sour cream": ["soured cream"],
    "parmesan": ["parmesan cheese", "parmigiano-reggiano", "parmigiano reggiano", "grated parmesan"],
    "cheddar": ["cheddar cheese", "sharp cheddar", "shredded cheddar"],
    "mozzarella": ["mozzarella cheese", "fresh mozzarella"],
    "feta": ["feta cheese", "crumbled feta"],
    "greek yogurt": ["plain greek yogurt"],
    "yogurt": ["plain yogurt", "natural yogurt"],
    # meat and fish
    "ground beef": ["minced beef", "beef mince", "lean ground beef"],
    "chicken breast": ["chicken breasts", "boneless skinless chicken breast",
                       "boneless skinless chicken breasts"],
    "chicken thigh": ["chicken thighs", "boneless skinless chicken thighs"],
    "shrimp": ["prawn", "prawns"],
    "bacon": ["bacon strips", "streaky bacon"],
    # pantry
    "salt": ["kosher salt", "sea salt", "table salt", "fine salt"],
    "black pepper": ["pepper", "ground black pepper", "freshly ground black pepper"],
    "olive oil": ["extra virgin olive oil", "extra-virgin olive oil", "evoo"],
    "vegetable oil": ["canola oil", "neutral oil", "sunflower oil"],
    "soy sauce": ["shoyu", "light soy sauce"],
    "chicken stock": ["chicken broth"],
    "vegetable stock": ["vegetable broth"],
    "maple syrup": ["pure maple syrup"],
    "honey": ["raw honey"],
}


def strip_accents(text):
    # "jalapeño" -> "jalapeno"
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


# Reverse lookup: any name -> canonical name.
NAME_TO_CANONICAL = {}
for canonical, others in SYNONYMS.items():
    NAME_TO_CANONICAL[canonical] = canonical
    for other in others:
        NAME_TO_CANONICAL[other] = canonical


def canonical_name(name):
    name = strip_accents(name.lower().strip())
    if name in NAME_TO_CANONICAL:
        return NAME_TO_CANONICAL[name]
    # Simple plural fallback: "carrots" -> "carrot".
    if name.endswith("s") and name[:-1] in NAME_TO_CANONICAL:
        return NAME_TO_CANONICAL[name[:-1]]
    if name.endswith("ies"):  # "berries" -> "berry"
        return name[:-3] + "y"
    if name.endswith("s") and not name.endswith("ss"):
        return name[:-1]
    return name


def is_known(name):
    """True if the name is one of our canonical ingredients."""
    return name in SYNONYMS
