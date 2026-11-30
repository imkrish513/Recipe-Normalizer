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

## Step 3: Run Tests

```bash
python -m pytest
```
