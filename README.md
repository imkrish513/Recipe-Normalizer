# Recipe Normalizer

CS 410 Fall 2026 - Krish Patel (krishp5) and Aditya Kumar (aditya65)

Recipe blogs usually pack a ton of text, ads, and inconsistent measurements around the actual instructions. We built Recipe Normalizer to pull out just the ingredients and steps from a recipe page (or pasted text), parse each ingredient line into a structured format with metric equivalents (`ml` and `g`), and let you search for things to cook based on what is already in your kitchen.

Because different sites call the same ingredient different things, the search normalizes common variants and US/UK names automatically (so typing `scallions` matches a recipe calling for `green onions`, and `prawns` matches `shrimp`).

---

## Step 1: Setup

Make sure you have Python 3.10+ installed, then create a virtual environment and install the dependencies from the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## Step 2: Use the CLI

**Parse a single recipe** (works on a saved HTML file, a live URL, or a plain-text file with `--text`):

```bash
# test offline using one of the HTML fixtures in the repo
python -m recipe_normalizer.cli parse tests/fixtures/banana_bread_jsonld.html

# fetch and parse a live URL
python -m recipe_normalizer.cli parse https://minimalistbaker.com/simple-pumpkin-soup/

# parse a plain-text recipe file
python -m recipe_normalizer.cli parse my_recipe.txt --text
```

**Scrape a list of URLs into a JSON file:**

```bash
python -m recipe_normalizer.cli scrape urls.txt -o data/recipes.json
```

**Rank a recipe JSON file against your pantry:**

```bash
python -m recipe_normalizer.cli match samples/recipes.json "eggs, flour, green onions" --must eggs --max-missing 2
```

---

## Step 3: Run Tests and Evaluation

Run the offline unit tests (uses local HTML fixtures in `tests/fixtures/`, no network needed):

```bash
python -m pytest
```

Run the parser and retrieval evaluation script:

```bash
python -m eval.evaluate
```

Current results on our test sets:
- **Ingredient parser:** **95.0%** (38/40) exact match on quantity, canonical unit, and name across `eval/labeled_ingredients.json`.
- **Pantry retrieval** (13 synonym-heavy queries over the 14 recipes in `samples/recipes.json`): **92.3% hit@1**, **100.0% hit@3**, **0.962 MRR** (compared to 76.9% hit@1 / 0.853 MRR for exact string matching).

## Known Limitations

- Many large recipe sites block bots via `robots.txt` or HTTP 403. We skip those rather than bypassing them; saving the page as HTML from a browser and passing the file works as a fallback.
- Synonyms are maintained by hand in `synonyms.py`, so uncommon ingredients or regional names won't match until they are added.
- Multiplied cans (`2 x 400g tins chopped tomatoes`) and reversed phrasing (`Juice of 1 lime`) aren't handled by the parser yet.
