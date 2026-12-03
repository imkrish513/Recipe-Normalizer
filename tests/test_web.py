from recipe_normalizer import web


def client():
    web.app.config["TESTING"] = True
    return web.app.test_client()


def test_search_page_ranks_recipes():
    page = client().get("/?pantry=scallions,+plain+flour").get_data(as_text=True)
    assert "Scallion Pancakes" in page
    assert "you can make this now" in page


def test_recipe_page_scales():
    n = next(i for i, r in enumerate(web.RECIPES) if r["title"] == "Fluffy Pancakes")
    page = client().get(f"/recipe/{n}?scale=2").get_data(as_text=True)
    assert "3 cups" in page  # 1 1/2 cups flour doubled
    assert client().get("/recipe/9999").status_code == 404


def test_normalize_pasted_text(tmp_path, monkeypatch):
    monkeypatch.setattr(web, "SAVED", tmp_path / "recipes.json")
    count = len(web.RECIPES)
    text = "Toast\nIngredients\n2 slices bread\n1 tbsp butter\nInstructions\n1. Toast the bread."
    response = client().post("/normalize", data={"text": text})
    assert response.status_code == 302
    assert (tmp_path / "recipes.json").exists()
    assert web.RECIPES[-1]["title"] == "Toast"
    web.RECIPES[:] = web.RECIPES[:count]  # leave the shared list as it was
