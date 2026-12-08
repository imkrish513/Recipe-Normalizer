"""Measure how well the parser and the recommender work.

    python -m eval.evaluate

Parser: compares quantity, unit and name for each hand-labeled line and
prints the lines it gets wrong. Three label sets:
  labeled_ingredients.json   40 lines we wrote ourselves
  labeled_real.json          99 lines sampled from the scraped recipes; we
                             looked at these failures while fixing the parser
  labeled_real_heldout.json  50 more scraped lines, labeled after the fixes
                             and never used to change the code: the honest number

Labeling convention: quantity is a number (the middle of a range, null if
none is given); unit is our canonical unit name or null for counted items;
name is the ingredient as you'd buy it, lowercase, without amounts, sizes,
prep words (chopped, fresh, large, ...), notes, or the "or ..." alternative.

Recommender: for each pantry we know which recipe the user is after. We
report how often it comes first (hit@1), in the top 3 / top 10, and the
mean reciprocal rank, for three versions of the ranking:
  exact-match baseline     ingredient names matched as exact strings, which
                           is what keyword search on most recipe sites does
  + normalized + synonyms  our parsing and synonym table, recipe coverage only
  + pantry coverage        final scoring (see matcher.py)
Query sets: retrieval_queries.json (sample recipes), retrieval_queries_real.json
(20 scraped recipes, used while designing the pantry-coverage score) and
retrieval_queries_heldout.json (10 more, written after it).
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


def evaluate_parser(filename, description):
    labeled = json.loads((HERE / filename).read_text())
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
    print(f"\nParser accuracy on {total} {description}")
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
    """Exact string match on the ingredient name, no synonyms or plurals.

    Returns recipe positions, best first."""
    pantry = {item.lower().strip() for item in pantry}
    results = []
    for index, recipe in enumerate(recipes):
        names = {p["name"] for p in recipe["parsed"] if p["name"]}
        score = len(names & pantry) / len(names) if names else 0
        results.append((-score, recipe["title"], index))
    results.sort()
    return [index for _, _, index in results]


def find_target(recipes, query):
    """Queries name their recipe by URL (scraped data) or by title (samples)."""
    key = "url" if "target_url" in query else "title"
    wanted = query.get("target_url") or query["target"]
    for index, recipe in enumerate(recipes):
        if recipe.get(key) == wanted:
            return index
    raise ValueError(f"query target not in dataset: {wanted}")


def retrieval_metrics(ranked_lists, targets):
    hit1 = hit3 = hit10 = rr = 0.0
    for ranked, target in zip(ranked_lists, targets):
        rank = ranked.index(target) + 1 if target in ranked else None
        if rank:
            hit1 += rank == 1
            hit3 += rank <= 3
            hit10 += rank <= 10
            rr += 1 / rank
    n = len(targets)
    return hit1 / n, hit3 / n, hit10 / n, rr / n


def evaluate_retrieval(recipes_path, queries_file, description):
    if not recipes_path.exists():
        print(f"\n(skipped {description}: {recipes_path} not found - run the scrape first, see README)")
        return
    recipes = load_dataset(recipes_path)
    queries = json.loads((HERE / queries_file).read_text())
    targets = [find_target(recipes, q) for q in queries]

    def ours(pantry, use_pantry_coverage):
        results = rank_recipes(recipes, pantry, top=len(recipes), use_pantry_coverage=use_pantry_coverage)
        return [r["index"] for r in results]

    rows = [
        ("exact-match baseline", [baseline_rank(recipes, q["pantry"]) for q in queries]),
        ("+ normalized + synonyms", [ours(q["pantry"], False) for q in queries]),
        ("+ pantry coverage (final)", [ours(q["pantry"], True) for q in queries]),
    ]
    print(f"\nRecommender on {len(queries)} pantry queries over {len(recipes)} {description}")
    print(f"  {'':28} {'hit@1':>6} {'hit@3':>6} {'hit@10':>6} {'MRR':>6}")
    for label, ranked in rows:
        h1, h3, h10, mrr = retrieval_metrics(ranked, targets)
        print(f"  {label:28} {h1:6.1%} {h3:6.1%} {h10:6.1%} {mrr:6.3f}")


if __name__ == "__main__":
    evaluate_parser("labeled_ingredients.json", "hand-written test lines")
    evaluate_parser("labeled_real.json", "scraped lines (used while fixing the parser)")
    evaluate_parser("labeled_real_heldout.json", "held-out scraped lines")
    evaluate_retrieval(ROOT / "samples" / "recipes.json", "retrieval_queries.json", "sample recipes")
    evaluate_retrieval(ROOT / "data" / "recipes.json", "retrieval_queries_real.json", "scraped recipes")
    evaluate_retrieval(ROOT / "data" / "recipes.json", "retrieval_queries_heldout.json", "scraped recipes (held-out queries)")
