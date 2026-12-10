import argparse
import json
import time
from pathlib import Path

from . import extract_recipe, normalize, rank_recipes
from .extract import cache_file, extract_from_text, fetch_html, is_url


def load_recipe(src):
    html = fetch_html(src)
    if html is None:
        return None
    r = extract_recipe(html, src if is_url(src) else "")
    if r is None:
        print(f"no recipe found: {src}")
        return None
    return normalize(r)


def load_dataset(path):
    data = json.loads(Path(path).read_text())
    for r in data:
        if "parsed" not in r:
            normalize(r)
    return data


def split_csv(text):
    if not text:
        return []
    return [x.strip() for x in text.split(",") if x.strip()]


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("parse")
    p1.add_argument("source")
    p1.add_argument("--text", action="store_true")

    p2 = sub.add_parser("scrape")
    p2.add_argument("urls")
    p2.add_argument("-o", "--output", default="data/recipes.json")

    p3 = sub.add_parser("match")
    p3.add_argument("recipes")
    p3.add_argument("pantry")
    p3.add_argument("--top", type=int, default=10)
    p3.add_argument("--must")
    p3.add_argument("--max-missing", type=int)

    args = parser.parse_args()

    if args.cmd == "parse":
        if args.text:
            r = extract_from_text(Path(args.source).read_text())
            if r:
                r = normalize(r)
        else:
            r = load_recipe(args.source)
        if r:
            print(json.dumps(r, indent=2))

    elif args.cmd == "scrape":
        urls = [u.strip() for u in Path(args.urls).read_text().splitlines() if u.strip()]
        saved = []
        for u in urls:
            if is_url(u) and not cache_file(u).exists():
                time.sleep(1)
            r = load_recipe(u)
            if r:
                saved.append(r)
                print("ok:", r["title"])
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(saved, indent=2))
        print(f"saved {len(saved)}/{len(urls)} recipes to {args.output}")

    elif args.cmd == "match":
        recipes = load_dataset(args.recipes)
        res = rank_recipes(
            recipes,
            split_csv(args.pantry),
            top=args.top,
            must_include=split_csv(args.must),
            max_missing=args.max_missing,
        )
        if not res:
            print("no matching recipes")
        for r in res:
            miss = ", ".join(r["missing"]) if r["missing"] else "none"
            print(f"{r['score']:.0%}  {r['title']}  (missing: {miss})")


if __name__ == "__main__":
    main()
