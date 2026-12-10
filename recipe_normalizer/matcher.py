import math

from .synonyms import SYNONYMS, canonical_name

STAPLES = {"salt", "black pepper", "salt and pepper", "water", "vegetable oil", "olive oil", "ice"}


def get_needed(recipe):
    names = set()
    for ing in recipe["parsed"]:
        if ing["canonical_name"] and ing["canonical_name"] not in STAPLES:
            names.add(ing["canonical_name"])
    return names


def in_pantry(name, pantry):
    if name in pantry:
        return True
    # let general item like "chicken" match "chicken breast", unless both are distinct known items
    words = set(name.split())
    for item in pantry:
        if set(item.split()).issubset(words) and not (item in SYNONYMS and name in SYNONYMS):
            return True
    return False


def rank_recipes(recipes, pantry_items, top=10, must_include=(), max_missing=None, use_pantry_coverage=True):
    pantry = {canonical_name(x) for x in pantry_items if x.strip()} - STAPLES
    must = {canonical_name(x) for x in must_include if x.strip()}

    # compute IDF weights across all recipes
    counts = {}
    for r in recipes:
        for name in get_needed(r):
            counts[name] = counts.get(name, 0) + 1

    n_docs = len(recipes)
    idf = {}
    for name, df in counts.items():
        idf[name] = math.log((n_docs + 1) / (df + 1)) + 1

    results = []
    for idx, r in enumerate(recipes):
        needed = get_needed(r)
        if not needed:
            continue

        ok = True
        for req in must:
            if not any(in_pantry(ing, {req}) for ing in needed):
                ok = False
                break
        if not ok:
            continue

        have = sorted(n for n in needed if in_pantry(n, pantry))
        missing = sorted(needed - set(have))
        if max_missing is not None and len(missing) > max_missing:
            continue

        if not pantry:
            score = 0.0
        else:
            total_w = sum(idf.get(n, 1.0) for n in needed)
            rec_cov = sum(idf.get(n, 1.0) for n in have) / total_w
            if not use_pantry_coverage:
                score = rec_cov
            else:
                used = [p for p in pantry if any(in_pantry(n, {p}) for n in needed)]
                pan_cov = len(used) / len(pantry)
                if rec_cov + pan_cov == 0:
                    score = 0.0
                else:
                    score = 2 * rec_cov * pan_cov / (rec_cov + pan_cov)

        results.append({
            "index": idx,
            "title": r["title"],
            "url": r.get("url", ""),
            "score": round(score, 3),
            "have": have,
            "missing": missing,
            "can_make": len(missing) == 0,
        })

    results.sort(key=lambda x: (-x["score"], len(x["missing"]), x["title"]))
    return results[:top]
