from pathlib import Path

from recipe_normalizer import extract_recipe
from recipe_normalizer.extract import extract_from_text

FIXTURES = Path(__file__).parent / "fixtures"


def read(name):
    return (FIXTURES / name).read_text()


def test_json_ld_with_graph_and_sections():
    recipe = extract_recipe(read("banana_bread_jsonld.html"))
    assert recipe["source"] == "json-ld"
    assert recipe["title"] == "Classic Banana Bread"
    assert len(recipe["ingredients"]) == 8
    assert recipe["ingredients"][-1] == "1 ½ cups all-purpose flour"
    assert len(recipe["steps"]) == 5
    assert recipe["steps"][0] == "Preheat the oven to 350°F."


def test_heading_fallback():
    recipe = extract_recipe(read("cookies_no_jsonld.html"))
    assert recipe["source"] == "headings"
    assert recipe["title"] == "Chocolate Chip Cookies"
    assert recipe["ingredients"][0] == "2 1/4 cups all-purpose flour"
    assert len(recipe["steps"]) == 3


def test_microdata():
    recipe = extract_recipe(read("pancakes_microdata.html"))
    assert recipe["source"] == "microdata"
    assert recipe["title"] == "Fluffy Pancakes"
    assert len(recipe["ingredients"]) == 5
    assert recipe["steps"][-1] == "Cook on a hot griddle."


def test_recipe_plugin_classes():
    recipe = extract_recipe(read("salsa_wprm.html"))
    assert recipe["source"] == "plugin"
    assert recipe["title"] == "Fresh Tomato Salsa"
    assert recipe["ingredients"][0] == "4 roma tomatoes, diced"
    assert recipe["ingredients"][3] == "1/4 cup coriander leaves"
    assert len(recipe["steps"]) == 2


def test_plain_text():
    text = """Garlic Butter Shrimp

    Ingredients:
    1 lb shrimp, peeled
    3 tbsp butter
    4 cloves garlic, minced

    Instructions:
    1. Melt the butter.
    2) Add garlic and shrimp.
    Step 3: Cook 3 minutes.
    """
    recipe = extract_from_text(text)
    assert recipe["title"] == "Garlic Butter Shrimp"
    assert recipe["ingredients"] == ["1 lb shrimp, peeled", "3 tbsp butter", "4 cloves garlic, minced"]
    assert recipe["steps"] == ["Melt the butter.", "Add garlic and shrimp.", "Cook 3 minutes."]


def test_no_recipe():
    assert extract_recipe("<html><body><p>hello</p></body></html>") is None
