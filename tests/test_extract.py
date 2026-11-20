from pathlib import Path

from recipe_normalizer import extract_recipe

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


def test_no_recipe():
    assert extract_recipe("<html><body><p>hello</p></body></html>") is None
