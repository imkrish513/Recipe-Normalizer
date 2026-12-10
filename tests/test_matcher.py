from recipe_normalizer import normalize, rank_recipes
from recipe_normalizer.matcher import in_pantry


def make_recipe(title, lines):
    return normalize({"title": title, "ingredients": lines})


SAMPLE = [
    make_recipe("Scallion Pancakes", ["2 cups flour", "4 scallions, sliced", "1 tsp salt"]),
    make_recipe("Beef Stew", ["1 lb ground beef", "2 potatoes", "1 onion"]),
    make_recipe("Garlic Shrimp", ["1 lb shrimp", "3 tbsp butter", "4 cloves garlic"]),
    make_recipe("Butter Cookies", ["2 cups flour", "1 cup butter", "1/2 cup sugar"]),
]


def test_synonym_matching():
    res = rank_recipes(SAMPLE, ["green onions", "all-purpose flour"])
    assert res[0]["title"] == "Scallion Pancakes"
    assert res[0]["score"] == 1.0
    assert res[0]["can_make"] is True


def test_idf_ranking():
    # shrimp is rarer than flour across SAMPLE so Garlic Shrimp should beat Butter Cookies
    res = rank_recipes(SAMPLE, ["shrimp", "flour"])
    titles = [r["title"] for r in res]
    assert titles.index("Garlic Shrimp") < titles.index("Butter Cookies")


def test_pantry_coverage_prevents_one_ingredient_winner():
    recipes = SAMPLE + [make_recipe("Hard-Boiled Eggs", ["4 eggs", "water"])]
    pantry = ["eggs", "flour", "butter", "sugar", "shrimp", "garlic"]
    res = rank_recipes(recipes, pantry)
    assert res[0]["title"] != "Hard-Boiled Eggs"


def test_filters_and_general_items():
    res = rank_recipes(SAMPLE, ["flour"], must_include=["butter"])
    assert {r["title"] for r in res} == {"Garlic Shrimp", "Butter Cookies"}

    res2 = rank_recipes(SAMPLE, ["flour", "butter"], max_missing=1)
    assert [r["title"] for r in res2] == ["Butter Cookies", "Scallion Pancakes"]

    assert in_pantry("chicken breast", {"chicken"})
    assert not in_pantry("green onion", {"onion"})
