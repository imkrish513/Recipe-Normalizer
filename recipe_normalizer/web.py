"""Small web UI.

    python -m recipe_normalizer.web     then open http://localhost:5050

Pages:
  /            enter what's in your kitchen, get ranked recipes
  /recipe/<n>  one recipe as a clean card, with scaling
  /normalize   paste a URL, a saved page, or recipe text and get a clean card;
               the recipe is saved to data/recipes.json so you can search it
"""

import json
import os
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, url_for

from . import extract_recipe, normalize, rank_recipes
from .cli import load_dataset, load_recipe, split_list
from .extract import extract_from_text
from .ingredients import format_quantity, scale

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples" / "recipes.json"
SAVED = ROOT / "data" / "recipes.json"

app = Flask(__name__)


def load_all():
    recipes = load_dataset(SAMPLES)
    if SAVED.exists():
        recipes += load_dataset(SAVED)
    return recipes


RECIPES = load_all()


def save_recipe(recipe):
    saved = json.loads(SAVED.read_text()) if SAVED.exists() else []
    saved.append(recipe)
    SAVED.parent.mkdir(exist_ok=True)
    SAVED.write_text(json.dumps(saved, indent=2, ensure_ascii=False))
    RECIPES.append(recipe)
    return len(RECIPES) - 1


@app.template_filter("amount")
def amount_filter(ingredient):
    """'1 1/2 cups' style text for a parsed ingredient."""
    quantity, unit = ingredient["quantity"], ingredient["unit"] or ""
    if unit and quantity is not None and quantity > 1:
        unit += "es" if unit.endswith(("ch", "sh")) else "s"
    parts = [format_quantity(quantity), unit]
    return " ".join(p for p in parts if p)


@app.route("/")
def search():
    pantry = request.args.get("pantry", "")
    must = request.args.get("must", "")
    max_missing = request.args.get("max_missing", "")
    results = None
    if pantry.strip():
        results = rank_recipes(
            RECIPES, split_list(pantry), top=20, must_include=split_list(must),
            max_missing=int(max_missing) if max_missing.isdigit() else None)
    return render_template("search.html", pantry=pantry, must=must,
                           max_missing=max_missing, results=results, count=len(RECIPES))


@app.route("/recipe/<int:n>")
def recipe(n):
    if not 0 <= n < len(RECIPES):
        abort(404)
    factor = request.args.get("scale", "1")
    try:
        factor = float(factor)
    except ValueError:
        factor = 1.0
    item = RECIPES[n]
    parsed = [scale(p, factor) for p in item["parsed"]]
    return render_template("recipe.html", recipe=item, parsed=parsed, n=n, factor=factor)


@app.route("/normalize", methods=["GET", "POST"])
def normalize_page():
    error = None
    if request.method == "POST":
        source = request.form.get("source", "").strip()
        text = request.form.get("text", "").strip()
        upload = request.files.get("page")
        recipe = None
        if upload and upload.filename:
            recipe = extract_recipe(upload.read().decode("utf-8", errors="replace"))
            recipe = normalize(recipe) if recipe else None
        elif source:
            recipe = load_recipe(source)
        elif text:
            recipe = extract_from_text(text)
            recipe = normalize(recipe) if recipe else None
        if recipe:
            return redirect(url_for("recipe", n=save_recipe(recipe)))
        error = ("Couldn't find a recipe there. If the site blocks scripts, save the page "
                 "from your browser and upload the file, or paste the recipe text.")
    return render_template("normalize.html", error=error)


if __name__ == "__main__":
    # 5000 is taken by AirPlay on macOS, so default to 5050.
    app.run(debug=True, port=int(os.environ.get("PORT", 5050)))
