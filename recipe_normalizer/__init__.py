from .extract import extract_recipe, extract_from_text, fetch_html
from .ingredients import parse_ingredient
from .matcher import rank_recipes


def normalize(recipe):
    recipe["parsed"] = [parse_ingredient(x) for x in recipe["ingredients"]]
    return recipe
