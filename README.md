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

Parse a recipe URL and print its structured ingredients and steps as JSON:

```bash
python -m recipe_normalizer.cli parse https://minimalistbaker.com/simple-pumpkin-soup/
```

Scrape a text file of URLs (one per line) into a local JSON dataset:

```bash
python -m recipe_normalizer.cli scrape urls.txt -o data/recipes.json
```

Rank saved recipes against a comma-separated list of pantry items:

```bash
python -m recipe_normalizer.cli match data/recipes.json "eggs, flour, green onions"
```

---

## Step 3: Run Tests

```bash
python -m pytest
```
