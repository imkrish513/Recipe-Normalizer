"""Pull the recipe out of a page's HTML.

Most recipe sites embed a schema.org Recipe object as JSON-LD for search
engines, so we try that first. If it is missing we fall back to looking
for lists under headings that say "Ingredients" and "Instructions".
"""

import html
import json

from bs4 import BeautifulSoup


def extract_recipe(html, url=""):
    """Return a dict with title, ingredients and steps, or None if no recipe found."""
    soup = BeautifulSoup(html, "html.parser")
    recipe = from_json_ld(soup) or from_headings(soup)
    if recipe is None:
        return None
    recipe["url"] = url
    return recipe


# ---------- JSON-LD ----------

def from_json_ld(soup):
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
        except json.JSONDecodeError:
            continue
        node = find_recipe_node(data)
        if node is not None:
            return {
                "title": clean(node.get("name", "")),
                "ingredients": [clean(i) for i in node.get("recipeIngredient", [])],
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
        return [clean(line) for line in instructions.split("\n") if clean(line)]
    steps = []
    for item in instructions:
        if isinstance(item, str):
            steps.append(clean(item))
        elif item.get("@type") == "HowToSection":
            steps.extend(read_steps(item.get("itemListElement", [])))
        else:
            steps.append(clean(item.get("text", "")))
    return [s for s in steps if s]


# ---------- heading fallback ----------

def from_headings(soup):
    ingredients = list_after_heading(soup, "ingredient")
    steps = list_after_heading(soup, ("instruction", "direction", "method"))
    if not ingredients:
        return None
    title = soup.find("h1")
    return {
        "title": clean(title.get_text()) if title else "",
        "ingredients": ingredients,
        "steps": steps,
        "source": "headings",
    }


def list_after_heading(soup, words):
    if isinstance(words, str):
        words = (words,)
    for heading in soup.find_all(["h2", "h3", "h4"]):
        text = heading.get_text().lower()
        if any(w in text for w in words):
            listing = heading.find_next(["ul", "ol"])
            if listing:
                return [clean(li.get_text()) for li in listing.find_all("li") if clean(li.get_text())]
    return []


def clean(text):
    # JSON-LD often still has HTML entities like &amp; in it.
    return " ".join(html.unescape(str(text)).split())
