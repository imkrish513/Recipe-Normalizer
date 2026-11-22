from recipe_normalizer import normalize, rank_recipes


def make(title, lines):
    return normalize({"title": title, "ingredients": lines})


def test_synonym_pantry_match_ranks_first():
    recipes = [
        make("Scallion Pancakes", ["2 cups flour", "4 scallions, sliced", "1 tsp salt"]),
        make("Beef Stew", ["1 lb ground beef", "2 potatoes", "1 onion"]),
    ]
    results = rank_recipes(recipes, ["green onions", "all-purpose flour"])
    assert results[0]["title"] == "Scallion Pancakes"
    assert results[0]["score"] == 1.0
    assert results[0]["missing"] == []
    assert results[1]["missing"] == ["ground beef", "onion", "potato"]
