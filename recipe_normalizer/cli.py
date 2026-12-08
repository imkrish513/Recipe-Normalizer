"""Command line entry point.

    python -m recipe_normalizer.cli parse https://example.com/some-recipe
    python -m recipe_normalizer.cli scrape urls.txt -o data/recipes.json
    python -m recipe_normalizer.cli match data/recipes.json "eggs, flour, scallions"
"""

import argparse
import json
import time
from pathlib import Path

from . import extract_recipe, normalize, rank_recipes
from .extract import extract_from_text
from .extract import cache_file as cache_path, fetch_html, is_url


def load_recipe(source):
    """source is a URL or a saved .html file."""
    html = fetch_html(source)
    if html is None:
        return None
    recipe = extract_recipe(html, source if is_url(source) else "")
    if recipe is None:
        print(f"no recipe found: {source}")
        return None
    return normalize(recipe)


def cmd_parse(args):
    if args.text:
        recipe = extract_from_text(Path(args.source).read_text())
        recipe = normalize(recipe) if recipe else None
    else:
        recipe = load_recipe(args.source)
    if recipe:
        print(json.dumps(recipe, indent=2, ensure_ascii=False))


def cmd_scrape(args):
    urls = [u.strip() for u in Path(args.urls).read_text().splitlines() if u.strip()]
    recipes = []
    for url in urls:
        if is_url(url) and not cache_path(url).exists():
            time.sleep(1)  # be polite to the sites
        recipe = load_recipe(url)
        if recipe:
            recipes.append(recipe)
            print(f"ok: {recipe['title']}")
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(recipes, indent=2))
    print(f"saved {len(recipes)}/{len(urls)} recipes to {args.output}")


def load_dataset(path):
    """Load saved recipes, parsing any that were stored without parsed ingredients."""
    recipes = json.loads(Path(path).read_text())
    return [r if "parsed" in r else normalize(r) for r in recipes]


def split_list(text):
    return [item.strip() for item in (text or "").split(",") if item.strip()]


def cmd_match(args):
    recipes = load_dataset(args.recipes)
    results = rank_recipes(recipes, split_list(args.pantry), top=args.top,
                           must_include=split_list(args.must), max_missing=args.max_missing)
    if not results:
        print("no recipes match")
    for result in results:
        missing = ", ".join(result["missing"]) or "nothing"
        print(f"{result['score']:.0%}  {result['title']}  (missing: {missing})")


def main():
    parser = argparse.ArgumentParser(prog="recipe_normalizer")
    sub = parser.add_subparsers(required=True)

    p = sub.add_parser("parse", help="fetch one recipe (URL or saved .html) and print it normalized")
    p.add_argument("source")
    p.add_argument("--text", action="store_true", help="source is a plain-text recipe file")
    p.set_defaults(func=cmd_parse)

    p = sub.add_parser("scrape", help="fetch a file of URLs into a JSON dataset")
    p.add_argument("urls")
    p.add_argument("-o", "--output", default="data/recipes.json")
    p.set_defaults(func=cmd_scrape)

    p = sub.add_parser("match", help="rank saved recipes against a pantry list")
    p.add_argument("recipes")
    p.add_argument("pantry", help="comma separated ingredients")
    p.add_argument("--top", type=int, default=10)
    p.add_argument("--must", help="comma separated ingredients every result must use")
    p.add_argument("--max-missing", type=int, help="hide recipes missing more than this")
    p.set_defaults(func=cmd_match)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
