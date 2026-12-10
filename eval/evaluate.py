import json
from pathlib import Path

from recipe_normalizer import parse_ingredient, rank_recipes
from recipe_normalizer.cli import load_dataset
from recipe_normalizer.synonyms import strip_accents

DIR = Path(__file__).parent
ROOT = DIR.parent


def norm_str(s):
    return strip_accents((s or "").lower().strip())


def eval_parser(fname, label):
    data = json.loads((DIR / fname).read_text())
    q_ok = u_ok = n_ok = all_ok = 0
    errors = []

    for row in data:
        got = parse_ingredient(row["line"])

        if got["quantity"] is None or row["quantity"] is None:
            qm = got["quantity"] is None and row["quantity"] is None
        else:
            qm = abs(got["quantity"] - row["quantity"]) < 0.01

        um = got["unit"] == row["unit"]
        nm = norm_str(got["name"]) == norm_str(row["name"])

        q_ok += int(qm)
        u_ok += int(um)
        n_ok += int(nm)
        if qm and um and nm:
            all_ok += 1
        else:
            errors.append((row, got))

    n = len(data)
    print(f"\nParser evaluation on {n} {label}:")
    print(f"  quantity: {q_ok}/{n} ({q_ok / n:.1%})")
    print(f"  unit:     {u_ok}/{n} ({u_ok / n:.1%})")
    print(f"  name:     {n_ok}/{n} ({n_ok / n:.1%})")
    print(f"  overall:  {all_ok}/{n} ({all_ok / n:.1%})")

    if errors:
        print("  Failed lines:")
        for want, got in errors:
            print(f"    {want['line']}")
            print(f"      got:  qty={got['quantity']}, unit={got['unit']}, name={got['name']!r}")
            print(f"      want: qty={want['quantity']}, unit={want['unit']}, name={want['name']!r}")


def exact_baseline(recipes, pantry):
    p_set = {x.lower().strip() for x in pantry}
    scored = []
    for idx, r in enumerate(recipes):
        names = {p["name"] for p in r["parsed"] if p["name"]}
        sc = len(names & p_set) / len(names) if names else 0
        scored.append((-sc, r["title"], idx))
    scored.sort()
    return [idx for _, _, idx in scored]


def get_target_idx(recipes, q):
    key = "url" if "target_url" in q else "title"
    val = q.get("target_url") or q["target"]
    for i, r in enumerate(recipes):
        if r.get(key) == val:
            return i
    raise ValueError(f"target not found: {val}")


def calc_metrics(rankings, targets):
    h1 = h3 = h10 = mrr = 0.0
    for ranked, target in zip(rankings, targets):
        if target in ranked:
            rank = ranked.index(target) + 1
            if rank == 1:
                h1 += 1
            if rank <= 3:
                h3 += 1
            if rank <= 10:
                h10 += 1
            mrr += 1.0 / rank
    n = len(targets)
    return h1 / n, h3 / n, h10 / n, mrr / n


def eval_retrieval(recipes_path, queries_file, label):
    if not recipes_path.exists():
        print(f"\n(skipping {label}: {recipes_path} not found, run scrape first)")
        return

    recipes = load_dataset(recipes_path)
    queries = json.loads((DIR / queries_file).read_text())
    targets = [get_target_idx(recipes, q) for q in queries]

    base_runs = [exact_baseline(recipes, q["pantry"]) for q in queries]
    no_cov_runs = [
        [r["index"] for r in rank_recipes(recipes, q["pantry"], top=len(recipes), use_pantry_coverage=False)]
        for q in queries
    ]
    final_runs = [
        [r["index"] for r in rank_recipes(recipes, q["pantry"], top=len(recipes), use_pantry_coverage=True)]
        for q in queries
    ]

    print(f"\nRetrieval evaluation ({len(queries)} queries over {len(recipes)} {label}):")
    for name, runs in [
        ("exact match baseline", base_runs),
        ("normalized + synonyms", no_cov_runs),
        ("+ pantry coverage", final_runs),
    ]:
        h1, h3, h10, mrr = calc_metrics(runs, targets)
        print(f"  {name:22s}  hit@1={h1:.1%}  hit@3={h3:.1%}  hit@10={h10:.1%}  MRR={mrr:.3f}")


if __name__ == "__main__":
    eval_parser("labeled_ingredients.json", "hand-written lines")
    eval_parser("labeled_real.json", "scraped lines (dev)")
    eval_parser("labeled_real_heldout.json", "scraped lines (held-out)")
    eval_retrieval(ROOT / "samples" / "recipes.json", "retrieval_queries.json", "sample recipes")
    eval_retrieval(ROOT / "data" / "recipes.json", "retrieval_queries_real.json", "scraped recipes")
    eval_retrieval(ROOT / "data" / "recipes.json", "retrieval_queries_heldout.json", "scraped recipes (held-out)")
