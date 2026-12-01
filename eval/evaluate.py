"""Measure how well the parser and the recommender work.

    python -m eval.evaluate

Parser: compares quantity, unit and name for each hand-labeled line in
eval/labeled_ingredients.json and prints the lines it gets wrong.

Recommender: for each pantry in eval/retrieval_queries.json we know which
sample recipe the user is after. We report how often it comes first
(hit@1), in the top 3 (hit@3), and the mean reciprocal rank. We compare
against a baseline that matches ingredient names as exact strings, with
no synonyms, which is what keyword search on most recipe sites does.
"""

import json
from pathlib import Path

from recipe_normalizer import parse_ingredient, rank_recipes
from recipe_normalizer.cli import load_dataset
from recipe_normalizer.synonyms import strip_accents

HERE = Path(__file__).parent
ROOT = HERE.parent


def same_name(a, b):
    return strip_accents((a or "").lower().strip()) == strip_accents((b or "").lower().strip())


def same_quantity(a, b):
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) < 0.01


def evaluate_parser():
    labeled = json.loads((HERE / "labeled_ingredients.json").read_text())
    correct = {"quantity": 0, "unit": 0, "name": 0, "all": 0}
    failures = []
    for item in labeled:
        got = parse_ingredient(item["line"])
        checks = {
            "quantity": same_quantity(got["quantity"], item["quantity"]),
            "unit": got["unit"] == item["unit"],
            "name": same_name(got["name"], item["name"]),
        }
        for field, ok in checks.items():
            correct[field] += ok
        if all(checks.values()):
            correct["all"] += 1
        else:
            failures.append((item, got, [f for f, ok in checks.items() if not ok]))

    total = len(labeled)
    print(f"Parser accuracy on {total} labeled lines")
    for field in ("quantity", "unit", "name", "all"):
        label = "all three fields" if field == "all" else field
        print(f"  {label:17} {correct[field] / total:6.1%}  ({correct[field]}/{total})")
    if failures:
        print("\n  Lines with a wrong field:")
        for item, got, wrong in failures:
            details = ", ".join(f"{f}: got {got[f]!r}, want {item[f]!r}" for f in wrong)
            print(f"    {item['line']!r} -> {details}")
    return correct["all"] / total


def baseline_rank(recipes, pantry):
    """Exact string match on the ingredient name, no synonyms or plurals."""
    pantry = {item.lower().strip() for item in pantry}
    results = []
    for recipe in recipes:
        names = {p["name"] for p in recipe["parsed"] if p["name"]}
        score = len(names & pantry) / len(names) if names else 0
        results.append((score, recipe["title"]))
    results.sort(key=lambda r: (-r[0], r[1]))
    return [title for _, title in results]


def retrieval_metrics(ranked_lists, targets):
    hit1 = hit3 = rr = 0.0
    for ranked, target in zip(ranked_lists, targets):
        rank = ranked.index(target) + 1 if target in ranked else None
        if rank:
            hit1 += rank == 1
            hit3 += rank <= 3
            rr += 1 / rank
    n = len(targets)
    return hit1 / n, hit3 / n, rr / n


def evaluate_retrieval():
    recipes = load_dataset(ROOT / "samples" / "recipes.json")
    queries = json.loads((HERE / "retrieval_queries.json").read_text())
    targets = [q["target"] for q in queries]

    ours = [[r["title"] for r in rank_recipes(recipes, q["pantry"], top=len(recipes))] for q in queries]
    base = [baseline_rank(recipes, q["pantry"]) for q in queries]

    print(f"\nRecommender on {len(queries)} pantry queries over {len(recipes)} recipes")
    print(f"  {'':28} {'hit@1':>6} {'hit@3':>6} {'MRR':>6}")
    for label, ranked in (("exact-match baseline", base), ("normalized + synonyms", ours)):
        h1, h3, mrr = retrieval_metrics(ranked, targets)
        print(f"  {label:28} {h1:6.1%} {h3:6.1%} {mrr:6.3f}")


if __name__ == "__main__":
    evaluate_parser()
    evaluate_retrieval()
