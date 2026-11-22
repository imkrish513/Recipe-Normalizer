"""Rank recipes by how well they fit what the user already has.

Prototype scoring: the share of a recipe's ingredients found in the
pantry, with pantry staples (salt, water, ...) assumed present. Ties go
to the recipe missing fewer ingredients.
"""

from .synonyms import canonical_name

STAPLES = {"salt", "black pepper", "water", "vegetable oil", "olive oil"}


def normalize_pantry(items):
    return {canonical_name(item) for item in items}


def score_recipe(recipe, pantry):
    """recipe["parsed"] is a list of parsed ingredients (see ingredients.py)."""
    needed = {ing["canonical_name"] for ing in recipe["parsed"] if ing["canonical_name"]}
    needed -= STAPLES
    if not needed:
        return 0.0, []
    have = needed & pantry
    missing = sorted(needed - pantry)
    return len(have) / len(needed), missing


def rank_recipes(recipes, pantry_items, top=10):
    pantry = normalize_pantry(pantry_items)
    results = []
    for recipe in recipes:
        score, missing = score_recipe(recipe, pantry)
        results.append({"title": recipe["title"], "url": recipe.get("url", ""),
                        "score": round(score, 3), "missing": missing})
    results.sort(key=lambda r: (-r["score"], len(r["missing"])))
    return results[:top]
