from recipe_normalizer import normalize, rank_recipes
from recipe_normalizer.matcher import in_pantry


def make(title, lines):
    return normalize({"title": title, "ingredients": lines})


RECIPES = [
    make("Scallion Pancakes", ["2 cups flour", "4 scallions, sliced", "1 tsp salt"]),
    make("Beef Stew", ["1 lb ground beef", "2 potatoes", "1 onion"]),
    make("Garlic Shrimp", ["1 lb shrimp", "3 tbsp butter", "4 cloves garlic"]),
    make("Butter Cookies", ["2 cups flour", "1 cup butter", "1/2 cup sugar"]),
]


def test_synonym_pantry_match_ranks_first():
    results = rank_recipes(RECIPES, ["green onions", "all-purpose flour"])
    assert results[0]["title"] == "Scallion Pancakes"
    assert results[0]["score"] == 1.0
    assert results[0]["can_make"]
    stew = next(r for r in results if r["title"] == "Beef Stew")
    assert stew["missing"] == ["ground beef", "onion", "potato"]


def test_rare_ingredients_weigh_more():
    # Both recipes have 1 of 3 ingredients in the pantry, but for the shrimp
    # it's the rare one (shrimp) and for the cookies the common one (flour).
    results = rank_recipes(RECIPES, ["shrimp", "flour"])
    titles = [r["title"] for r in results]
    assert titles.index("Garlic Shrimp") < titles.index("Butter Cookies")


def test_must_include_and_max_missing():
    results = rank_recipes(RECIPES, ["flour"], must_include=["butter"])
    assert {r["title"] for r in results} == {"Garlic Shrimp", "Butter Cookies"}

    results = rank_recipes(RECIPES, ["flour", "butter"], max_missing=1)
    assert [r["title"] for r in results] == ["Butter Cookies", "Scallion Pancakes"]


def test_tiny_recipe_does_not_win_on_one_ingredient():
    recipes = RECIPES + [make("Hard-Boiled Eggs", ["4 eggs", "water"])]
    pantry = ["eggs", "flour", "butter", "sugar", "shrimp", "garlic"]
    results = rank_recipes(recipes, pantry)
    assert results[0]["title"] != "Hard-Boiled Eggs"


def test_general_pantry_item_covers_specific():
    assert in_pantry("chicken breast", {"chicken"})
    assert in_pantry("boneless chicken wing", {"chicken"})
    assert not in_pantry("green onion", {"onion"})
