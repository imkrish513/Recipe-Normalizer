import json
import os
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, url_for

from . import extract_recipe, normalize, rank_recipes
from .cli import load_dataset, load_recipe, split_csv
from .extract import extract_from_text
from .ingredients import format_quantity, scale

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples" / "recipes.json"
SAVED = ROOT / "data" / "recipes.json"

app = Flask(__name__)

RECIPES = load_dataset(SAMPLES)
if SAVED.exists():
    RECIPES.extend(load_dataset(SAVED))


@app.template_filter("amount")
def amount_filter(ing):
    qty = ing["quantity"]
    unit = ing["unit"] or ""
    if unit and qty is not None and qty > 1:
        if unit.endswith(("ch", "sh")):
            unit += "es"
        else:
            unit += "s"
    q_str = format_quantity(qty)
    return f"{q_str} {unit}".strip()


@app.route("/")
def search():
    pantry = request.args.get("pantry", "")
    must = request.args.get("must", "")
    max_missing = request.args.get("max_missing", "")
    results = None

    if pantry.strip():
        mm = int(max_missing) if max_missing.isdigit() else None
        results = rank_recipes(
            RECIPES,
            split_csv(pantry),
            top=20,
            must_include=split_csv(must),
            max_missing=mm,
        )
    return render_template(
        "search.html",
        pantry=pantry,
        must=must,
        max_missing=max_missing,
        results=results,
        count=len(RECIPES),
    )


@app.route("/recipe/<int:n>")
def recipe(n):
    if n < 0 or n >= len(RECIPES):
        abort(404)
    try:
        factor = float(request.args.get("scale", "1"))
    except ValueError:
        factor = 1.0

    r = RECIPES[n]
    scaled = [scale(p, factor) for p in r["parsed"]]
    return render_template("recipe.html", recipe=r, parsed=scaled, n=n, factor=factor)


@app.route("/normalize", methods=["GET", "POST"])
def normalize_page():
    error = None
    if request.method == "POST":
        src = request.form.get("source", "").strip()
        txt = request.form.get("text", "").strip()
        f = request.files.get("page")
        r = None

        if f and f.filename:
            raw = f.read().decode("utf-8", errors="replace")
            r = extract_recipe(raw)
            if r:
                r = normalize(r)
        elif src:
            r = load_recipe(src)
        elif txt:
            r = extract_from_text(txt)
            if r:
                r = normalize(r)

        if r:
            saved = json.loads(SAVED.read_text()) if SAVED.exists() else []
            saved.append(r)
            SAVED.parent.mkdir(exist_ok=True)
            SAVED.write_text(json.dumps(saved, indent=2))
            RECIPES.append(r)
            return redirect(url_for("recipe", n=len(RECIPES) - 1))

        error = "Could not extract a recipe. Try uploading the saved HTML file or pasting the text."
    return render_template("normalize.html", error=error)


if __name__ == "__main__":
    # port 5000 is used by AirPlay on mac
    port = int(os.environ.get("PORT", 5050))
    app.run(debug=True, port=port)
