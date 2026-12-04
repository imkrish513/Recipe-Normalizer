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

## Step 2: Run the Web App

The easiest way to try everything out is through the Flask web interface:

```bash
python -m recipe_normalizer.web
```

Open `http://localhost:5050` in your browser (we default to port `5050` since macOS uses `5000` for AirPlay). Out of the box, the app loads 14 starter recipes from `samples/recipes.json` so you can test it immediately without scraping anything first.

Here is what you can do in the UI:

1. **Search by what you have:** On the home page, type a comma-separated list of ingredients in your kitchen, for example:
   ```text
   eggs, flour, butter, scallions, milk
   ```
   You can also fill in **Must include** (if you want to force every result to use a specific ingredient, like `spinach`) or **Max missing** (e.g. `1` or `2` if you only want recipes you can make right now or with a quick grocery run). Common staples like salt, black pepper, water, and cooking oil are assumed automatically.
2. **View and scale a recipe:** Click any recipe in the results to open a clean card showing the ingredients, prep notes, metric conversions, and numbered instructions. Use the `0.5x`, `1x`, `2x`, and `3x` buttons at the top of the card to scale quantities up or down.
3. **Clean up and save a new recipe:** Click **Add Recipe** in the top bar. You can:
   - Paste a recipe URL directly,
   - Upload a `.html` file saved from your browser (`File -> Save Page As`), which works around recipe sites that block automated requests with HTTP 403, or
   - Paste plain recipe text as long as it has `Ingredients` and `Instructions` lines.

   Normalized recipes are saved to `data/recipes.json` and become searchable right away.

---

## Step 3: Load the ~300-Recipe Scraped Dataset (Optional)

If you want a bigger collection to search over (and to run the full evaluation benchmark), `datasets/urls.txt` has 330 recipe URLs sampled from 6 sites whose `robots.txt` allows scraping (55 pages each from Minimalist Baker, Love and Lemons, RecipeTin Eats, Pinch of Yum, BBC Good Food, and Food.com).

To download and normalize them into `data/recipes.json`:

```bash
python -m recipe_normalizer.cli scrape datasets/urls.txt -o data/recipes.json
```

A few things to expect when running this:
- It takes around 5 to 6 minutes on the first run because the scraper waits 1 second between uncached requests to be polite to the servers.
- Downloaded HTML is cached in `.cache/`, so re-running it later finishes in a couple seconds.
- Out of the 330 URLs, 294 extract cleanly as recipes (the other 36 pages in the random sitemap sample are non-recipe blog updates or roundup posts).
- Once `data/recipes.json` is generated, restart `python -m recipe_normalizer.web` and your pantry searches will run across both the starter set and all 294 scraped recipes.

If you ever want to re-sample `datasets/urls.txt` from the sites' XML sitemaps yourself, run:

```bash
python -m datasets.collect_urls
```

---

## Step 4: Use the CLI Directly

You can also run each stage from the terminal without starting the web server.

**Parse a single recipe** (works on a saved HTML file, a live URL, or a plain-text file with `--text`):

```bash
# test offline using one of the HTML fixtures in the repo
python -m recipe_normalizer.cli parse tests/fixtures/banana_bread_jsonld.html

# fetch and parse a live URL
python -m recipe_normalizer.cli parse https://minimalistbaker.com/simple-pumpkin-soup/

# parse a plain-text recipe file
python -m recipe_normalizer.cli parse my_recipe.txt --text
```

**Rank a recipe JSON file against your pantry:**

```bash
python -m recipe_normalizer.cli match samples/recipes.json "eggs, flour, green onions" --must eggs --max-missing 2
```

If you ran Step 3, swap `samples/recipes.json` for `data/recipes.json` to match against the scraped recipes.

---

## Step 5: Run Tests and Evaluation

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

---

## Code Layout

- `recipe_normalizer/fetch.py` - downloads pages while checking `robots.txt` and caching HTML in `.cache/`.
- `recipe_normalizer/extract.py` - extracts recipes using JSON-LD, schema.org microdata, WordPress recipe plugin selectors, heading heuristics, or plain text.
- `recipe_normalizer/ingredients.py` - parses quantities, fractions, ranges, units, and prep notes, plus recipe scaling.
- `recipe_normalizer/units.py` - canonical unit aliases and metric conversions (`ml` / `g`).
- `recipe_normalizer/synonyms.py` - lookup dictionary mapping ~70 common ingredients and US/UK variants to canonical names, with basic plural and accent handling.
- `recipe_normalizer/matcher.py` - IDF-weighted pantry ranking, ignoring basic kitchen staples.
- `recipe_normalizer/sitemap.py` and `datasets/` - `collect_urls.py` sitemap sampler and `urls.txt` (330 recipe URLs).
- `recipe_normalizer/cli.py` and `recipe_normalizer/web.py` - CLI entry point and Flask web app (`recipe_normalizer/templates/`).
- `samples/` and `eval/` - starter recipes, labeled ingredient datasets, pantry queries, and `evaluate.py`.

## Known Limitations

- Many large recipe sites (like Serious Eats or Budget Bytes) block bots via `robots.txt` or HTTP 403. We skip those rather than bypassing them; saving the page as HTML from a browser and uploading/passing the file works as a fallback.
- Synonyms are maintained by hand in `synonyms.py`, so uncommon ingredients or regional names won't match until they are added.
- Multiplied cans (`2 x 400g tins chopped tomatoes`) and reversed phrasing (`Juice of 1 lime`) aren't handled by the parser yet.
