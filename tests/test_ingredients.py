import pytest

from recipe_normalizer import parse_ingredient
from recipe_normalizer.ingredients import format_quantity, scale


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
    ("1-1/2 cups water", 1.5, "cup", "water", ""),
    ("1 ½ cups rice", 1.5, "cup", "rice", ""),
    ("a pinch of nutmeg", 1.0, "pinch", "nutmeg", ""),
    ("two eggs", 2.0, None, "eggs", ""),
    ("half a cup milk", 0.5, "cup", "milk", ""),
    ("1 to 2 tablespoons honey", 1.5, "tablespoon", "honey", ""),
    ("1/2 cup butter or margarine, softened", 0.5, "cup", "butter", "softened, or margarine"),
    ("1 bunch cilantro, roughly chopped", 1.0, "bunch", "cilantro", "roughly chopped"),
    ("- 3 sprigs thyme", 3.0, "sprig", "thyme", ""),
    ("Olive oil, for greasing", None, None, "olive oil", "for greasing"),
    # Formats seen in scraped recipes:
    ("2 cloves garlic ((minced))", 2.0, "clove", "garlic", "minced"),
    ("1 garlic clove ((large), minced)", 1.0, "clove", "garlic", "(large), minced"),
    ("2 heaping Tbsp lemon zest", 2.0, "tablespoon", "lemon zest", "heaping"),
    ("4 tbsp /70g white sugar", 4.0, "tablespoon", "white sugar", "70 g"),
    ("2 14 ounce cans tomatoes, undrained", 2.0, "can", "tomatoes", "14 ounce, undrained"),
    ("1/4 cup green onions for topping", 0.25, "cup", "green onions", "for topping"),
    ("1 carrot peeled and diced", 1.0, None, "carrot", "peeled, diced"),
    ("2 cloves", 2.0, None, "cloves", ""),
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


def test_plus_amount_is_added():
    result = parse_ingredient("1 cup plus 2 tablespoons flour")
    assert result["name"] == "flour"
    assert result["notes"] == "plus 2 tablespoons"
    assert result["metric_quantity"] == pytest.approx(236.6 + 29.6, abs=0.2)


def test_scale_and_format():
    doubled = scale(parse_ingredient("3/4 cup sugar"), 2)
    assert doubled["quantity"] == 1.5
    assert format_quantity(doubled["quantity"]) == "1 1/2"
    assert format_quantity(1 / 3) == "1/3"
    assert format_quantity(2.0) == "2"
    assert format_quantity(None) == ""


def test_synonyms_in_canonical_name():
    assert parse_ingredient("4 scallions, sliced")["canonical_name"] == "green onion"
    assert parse_ingredient("1 tsp bicarbonate of soda")["canonical_name"] == "baking soda"
    assert parse_ingredient("2 carrots")["canonical_name"] == "carrot"
