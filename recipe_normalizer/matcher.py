"""Rank recipes by how well they fit what the user already has.

Scoring:
- Every recipe ingredient gets a weight from how rare it is across the
  recipe collection (IDF). Flour and butter show up everywhere, so having
  them says little; having the shrimp a recipe needs says a lot.
- Recipe coverage: the weight of the ingredients you have divided by the
  weight of all the ingredients the recipe needs. Staples (salt, water,
  ...) are assumed to be in every kitchen and are left out.
- Pantry coverage: the share of your (non-staple) pantry items the recipe
  uses. Without it, a one-ingredient "recipe" like hard-boiled eggs scores
  100% for anyone who has eggs.
- The score combines the two like F1 combines precision and recall
  (harmonic mean), so a recipe has to do well on both.
- Ties go to the recipe missing fewer ingredients.
"""

import math

from .synonyms import canonical_name, is_known

STAPLES = {"salt", "black pepper", "salt and pepper", "water", "vegetable oil", "olive oil", "ice"}


def needed_ingredients(recipe):
    names = {ing["canonical_name"] for ing in recipe["parsed"] if ing["canonical_name"]}
    return names - STAPLES


def ingredient_weights(recipes):
    """IDF weight for every ingredient name in the collection."""
    counts = {}
    for recipe in recipes:
        for name in needed_ingredients(recipe):
            counts[name] = counts.get(name, 0) + 1
    total = len(recipes)
    return {name: math.log((total + 1) / (count + 1)) + 1 for name, count in counts.items()}


def in_pantry(name, pantry):
    """Exact match, or a general pantry item covering a more specific one.

    "chicken" in the pantry covers "chicken breast", but "onion" does not
    cover "green onion": when both names are separate ingredients in our
    synonym table they are treated as different things.
    """
    if name in pantry:
        return True
    words = set(name.split())
    for item in pantry:
        if set(item.split()) <= words and not (is_known(item) and is_known(name)):
            return True
    return False


def score_recipe(recipe, pantry, weights, use_pantry_coverage=True):
    needed = needed_ingredients(recipe)
    if not needed or not pantry:
        return 0.0, [], sorted(needed)
    have = sorted(n for n in needed if in_pantry(n, pantry))
    missing = sorted(needed - set(have))

    total = sum(weights.get(n, 1.0) for n in needed)
    recipe_coverage = sum(weights.get(n, 1.0) for n in have) / total
    if not use_pantry_coverage:  # older scoring, kept for the evaluation
        return recipe_coverage, have, missing
    used = [item for item in pantry if any(in_pantry(n, {item}) for n in needed)]
    pantry_coverage = len(used) / len(pantry)

    if recipe_coverage + pantry_coverage == 0:
        return 0.0, have, missing
    score = 2 * recipe_coverage * pantry_coverage / (recipe_coverage + pantry_coverage)
    return score, have, missing


def rank_recipes(recipes, pantry_items, top=10, must_include=(), max_missing=None,
                 use_pantry_coverage=True):
    """Return the best recipes for a pantry.

    must_include: ingredients every result has to use (e.g. what's about to go bad).
    max_missing: drop recipes missing more than this many ingredients.
    """
    pantry = {canonical_name(item) for item in pantry_items if item.strip()} - STAPLES
    required = {canonical_name(item) for item in must_include if item.strip()}
    weights = ingredient_weights(recipes)

    results = []
    for index, recipe in enumerate(recipes):
        needed = needed_ingredients(recipe)
        if any(not in_pantry_any(r, needed) for r in required):
            continue
        score, have, missing = score_recipe(recipe, pantry, weights, use_pantry_coverage)
        if max_missing is not None and len(missing) > max_missing:
            continue
        results.append({
            "index": index,  # position in the recipes list passed in
            "title": recipe["title"],
            "url": recipe.get("url", ""),
            "score": round(score, 3),
            "have": have,
            "missing": missing,
            "can_make": not missing,
        })
    results.sort(key=lambda r: (-r["score"], len(r["missing"]), r["title"]))
    return results[:top]


def in_pantry_any(required, needed):
    """True if a required ingredient is one of the recipe's ingredients."""
    return any(in_pantry(name, {required}) for name in needed)
