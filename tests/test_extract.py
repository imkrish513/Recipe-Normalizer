from pathlib import Path

from recipe_normalizer import extract_recipe
from recipe_normalizer.extract import extract_from_text

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name):
    return (FIXTURES / name).read_text()


def test_jsonld():
    r = extract_recipe(load_fixture("banana_bread_jsonld.html"))
    assert r["source"] == "json-ld"
    assert r["title"] == "Classic Banana Bread"
    assert len(r["ingredients"]) == 8
    assert r["ingredients"][-1] == "1 ½ cups all-purpose flour"
    assert len(r["steps"]) == 5


def test_headings_fallback():
    r = extract_recipe(load_fixture("cookies_no_jsonld.html"))
    assert r["source"] == "headings"
    assert r["title"] == "Chocolate Chip Cookies"
    assert r["ingredients"][0] == "2 1/4 cups all-purpose flour"
    assert len(r["steps"]) == 3


def test_headings_ignore_comments():
    html = """
    <html><body>
      <h1>Blog Post</h1>
      <div id="comments">
        <h3>Ingredients I swapped</h3>
        <ul><li>1 cup butter</li></ul>
      </div>
    </body></html>
    """
    assert extract_recipe(html) is None


def test_microdata():
    r = extract_recipe(load_fixture("pancakes_microdata.html"))
    assert r["source"] == "microdata"
    assert r["title"] == "Fluffy Pancakes"
    assert len(r["ingredients"]) == 5


def test_plugin_selectors():
    r = extract_recipe(load_fixture("salsa_wprm.html"))
    assert r["source"] == "plugin"
    assert r["title"] == "Fresh Tomato Salsa"
    assert r["ingredients"][0] == "4 roma tomatoes, diced"
    assert len(r["steps"]) == 2


def test_plain_text():
    txt = """Garlic Butter Shrimp

    Ingredients:
    1 lb shrimp, peeled
    3 tbsp butter
    4 cloves garlic, minced

    Instructions:
    1. Melt the butter.
    2) Add garlic and shrimp.
    Step 3: Cook 3 minutes.
    """
    r = extract_from_text(txt)
    assert r["title"] == "Garlic Butter Shrimp"
    assert len(r["ingredients"]) == 3
    assert r["steps"][0] == "Melt the butter."


def test_empty_page():
    assert extract_recipe("<html><body><p>nothing here</p></body></html>") is None
