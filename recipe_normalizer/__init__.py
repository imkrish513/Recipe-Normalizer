from .extract import extract_recipe
from .ingredients import parse_ingredient
from .matcher import rank_recipes


def normalize(recipe):
    """Add parsed ingredients to an extracted recipe."""
    recipe["parsed"] = [parse_ingredient(line) for line in recipe["ingredients"]]
    return recipe
