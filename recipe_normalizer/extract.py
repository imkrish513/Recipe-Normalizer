"""Pull the recipe out of a page's HTML, or out of plain pasted text.

We try these in order and keep the first that finds ingredients:

1. schema.org Recipe JSON-LD, which most recipe sites embed for search engines
2. schema.org microdata (itemprop="recipeIngredient" and friends)
3. the CSS classes of common WordPress recipe plugins
4. lists under headings that say "Ingredients" and "Instructions"
"""

import html
import json
import re

from bs4 import BeautifulSoup


def extract_recipe(page, url=""):
    """Return a dict with title, ingredients and steps, or None if no recipe found."""
    soup = BeautifulSoup(page, "html.parser")
    recipe = (from_json_ld(soup) or from_microdata(soup)
              or from_plugin_classes(soup) or from_headings(soup))
    if recipe is None:
        return None
    if not recipe["title"]:
        recipe["title"] = page_title(soup)
    recipe["url"] = url
    return recipe


# ---------- 1. JSON-LD ----------

def from_json_ld(soup):
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "", strict=False)
        except json.JSONDecodeError:
            continue
        node = find_recipe_node(data)
        if node is None:
            continue
        ingredients = node.get("recipeIngredient") or node.get("ingredients") or []
        if isinstance(ingredients, str):
            ingredients = [ingredients]
        if not ingredients:
            continue
        return {
            "title": clean(node.get("name", "")),
            "ingredients": [clean(i) for i in ingredients if clean(i)],
            "steps": read_steps(node.get("recipeInstructions", [])),
            "source": "json-ld",
        }
    return None


def find_recipe_node(data):
    """JSON-LD can be a dict, a list, or a dict with an @graph list."""
    if isinstance(data, list):
        for item in data:
            found = find_recipe_node(item)
            if found is not None:
                return found
        return None
    if not isinstance(data, dict):
        return None
    kind = data.get("@type")
    if kind == "Recipe" or (isinstance(kind, list) and "Recipe" in kind):
        return data
    if "@graph" in data:
        return find_recipe_node(data["@graph"])
    return None


def read_steps(instructions):
    """Instructions can be a string, a list of strings, HowToSteps, or HowToSections."""
    if isinstance(instructions, str):
        # Some sites put HTML inside the string.
        text = BeautifulSoup(instructions, "html.parser").get_text("\n")
        return [clean(line) for line in text.split("\n") if clean(line)]
    if isinstance(instructions, dict):
        instructions = [instructions]
    steps = []
    for item in instructions:
        if isinstance(item, str):
            steps.append(clean(item))
        elif item.get("@type") == "HowToSection":
            steps.extend(read_steps(item.get("itemListElement", [])))
        else:
            steps.append(clean(item.get("text", "")))
    return [s for s in steps if s]


# ---------- 2. microdata ----------

def from_microdata(soup):
    ingredients = soup.find_all(itemprop=["recipeIngredient", "ingredients"])
    if not ingredients:
        return None
    steps = []
    for tag in soup.find_all(itemprop="recipeInstructions"):
        items = tag.find_all("li")
        steps += [text_of(li) for li in items] if items else [text_of(tag)]
    scope = soup.find(itemtype=re.compile("schema.org/Recipe"))
    name = scope.find(itemprop="name") if scope else None
    return {
        "title": text_of(name) if name else "",
        "ingredients": [text_of(t) for t in ingredients if text_of(t)],
        "steps": [s for s in steps if s],
        "source": "microdata",
    }


# ---------- 3. recipe plugin classes ----------

# (ingredient selector, step selector, title selector) for popular plugins.
PLUGINS = [
    (".wprm-recipe-ingredient", ".wprm-recipe-instruction-text", ".wprm-recipe-name"),      # WP Recipe Maker
    (".tasty-recipes-ingredients li", ".tasty-recipes-instructions li", ".tasty-recipes-title"),
    (".mv-create-ingredients li", ".mv-create-instructions li", ".mv-create-title"),       # Mediavine Create
    (".ingredients li", ".instructions li", ""),
]


def from_plugin_classes(soup):
    for ingredient_sel, step_sel, title_sel in PLUGINS:
        ingredients = [text_of(t) for t in soup.select(ingredient_sel) if text_of(t)]
        if not ingredients:
            continue
        title = soup.select_one(title_sel) if title_sel else None
        return {
            "title": text_of(title) if title else "",
            "ingredients": ingredients,
            "steps": [text_of(t) for t in soup.select(step_sel) if text_of(t)],
            "source": "plugin",
        }
    return None


# ---------- 4. headings ----------

STEP_WORDS = ("instruction", "direction", "method", "preparation", "steps")


def from_headings(soup):
    ingredients = list_after_heading(soup, ("ingredient",))
    if not ingredients:
        return None
    title = soup.find("h1")
    return {
        "title": text_of(title) if title else "",
        "ingredients": ingredients,
        "steps": list_after_heading(soup, STEP_WORDS),
        "source": "headings",
    }


def list_after_heading(soup, words):
    for heading in soup.find_all(["h2", "h3", "h4", "strong"]):
        text = heading.get_text().lower().strip()
        # A real section heading is short ("Ingredients", "For the sauce
        # ingredients"); a long one is a sentence that mentions the word.
        if len(text) > 40 or in_comments(heading):
            continue
        if any(w in text for w in words):
            listing = heading.find_next(["ul", "ol"])
            if listing and not in_comments(listing):
                return [text_of(li) for li in listing.find_all("li") if text_of(li)]
    return []


def in_comments(tag):
    """True if the tag sits inside a reader-comments section."""
    for parent in tag.parents:
        label = " ".join(parent.get("class", []) or []) + " " + (parent.get("id") or "")
        if "comment" in label.lower():
            return True
    return False


# ---------- plain text ----------

def extract_from_text(text, title=""):
    """Parse a recipe pasted as plain text with "Ingredients" / "Instructions" lines."""
    section = None
    ingredients, steps = [], []
    lines = [clean(line) for line in text.splitlines()]
    for line in lines:
        if not line:
            continue
        lower = line.lower().rstrip(":")
        if lower.startswith("ingredient"):
            section = "ingredients"
        elif any(lower.startswith(w) for w in STEP_WORDS):
            section = "steps"
        elif section == "ingredients":
            ingredients.append(line)
        elif section == "steps":
            steps.append(re.sub(r"^(?:step\s*)?\d+[.):]\s*", "", line, flags=re.IGNORECASE))
        elif not title:
            title = line  # first line before any section is the title
    if not ingredients:
        return None
    return {"title": title, "ingredients": ingredients, "steps": steps,
            "source": "text", "url": ""}


# ---------- helpers ----------

def page_title(soup):
    heading = soup.find("h1")
    if heading:
        return text_of(heading)
    return clean(soup.title.string) if soup.title and soup.title.string else ""


def text_of(tag):
    return clean(tag.get_text(" ")) if tag else ""


def clean(text):
    # JSON-LD often still has HTML entities like &amp; in it.
    text = " ".join(html.unescape(str(text)).split())
    # get_text(" ") can leave a space before punctuation: "flour , sifted".
    return re.sub(r"\s+([,.;:)])", r"\1", text).replace("( ", "(")
