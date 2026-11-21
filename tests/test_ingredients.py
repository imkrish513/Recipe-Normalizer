import pytest

from recipe_normalizer import parse_ingredient


@pytest.mark.parametrize("line, quantity, unit, name, notes", [
    ("1 1/2 cups all-purpose flour, sifted", 1.5, "cup", "all-purpose flour", "sifted"),
    ("½ cup sugar", 0.5, "cup", "sugar", ""),
    ("1½ cups milk", 1.5, "cup", "milk", ""),
    ("2-3 cloves garlic, minced", 2.5, "clove", "garlic", "minced"),
    ("1 (14 oz) can diced tomatoes", 1.0, "can", "tomatoes", "14 oz, diced"),
    ("3 large eggs", 3.0, None, "eggs", "large"),
    ("2 Tbsp. butter, melted", 2.0, "tablespoon", "butter", "melted"),
    ("1 cup of finely chopped onion", 1.0, "cup", "onion", "finely, chopped"),
    ("Salt and pepper to taste", None, None, "salt and pepper", "to taste"),
    ("200g dark chocolate", 200.0, "gram", "dark chocolate", ""),
    ("1 T olive oil", 1.0, "tablespoon", "olive oil", ""),
    ("1 t vanilla", 1.0, "teaspoon", "vanilla", ""),
])
def test_parse(line, quantity, unit, name, notes):
    result = parse_ingredient(line)
    assert result["quantity"] == quantity
    assert result["unit"] == unit
    assert result["name"] == name
    assert result["notes"] == notes


def test_metric_conversion():
    result = parse_ingredient("2 cups flour")
    assert result["metric_unit"] == "ml"
    assert result["metric_quantity"] == pytest.approx(473.2, abs=0.1)

    result = parse_ingredient("1 lb ground beef")
    assert result["metric_unit"] == "g"
    assert result["metric_quantity"] == pytest.approx(453.6, abs=0.1)


def test_synonyms_in_canonical_name():
    assert parse_ingredient("4 scallions, sliced")["canonical_name"] == "green onion"
    assert parse_ingredient("1 tsp bicarbonate of soda")["canonical_name"] == "baking soda"
    assert parse_ingredient("2 carrots")["canonical_name"] == "carrot"
