from recipe_normalizer import web


def get_client():
    web.app.config["TESTING"] = True
    return web.app.test_client()


def test_search_and_scale():
    c = get_client()
    html = c.get("/?pantry=scallions,+plain+flour").get_data(as_text=True)
    assert "Scallion Pancakes" in html
    assert "you can make this now" in html

    idx = next(i for i, r in enumerate(web.RECIPES) if r["title"] == "Fluffy Pancakes")
    scaled_html = c.get(f"/recipe/{idx}?scale=2").get_data(as_text=True)
    assert "3 cups" in scaled_html
    assert c.get("/recipe/999").status_code == 404


def test_add_recipe_text(tmp_path, monkeypatch):
    monkeypatch.setattr(web, "SAVED", tmp_path / "recipes.json")
    old_len = len(web.RECIPES)

    txt = "Toast\nIngredients\n2 slices bread\n1 tbsp butter\nInstructions\n1. Toast bread."
    resp = get_client().post("/normalize", data={"text": txt})
    assert resp.status_code == 302
    assert web.RECIPES[-1]["title"] == "Toast"

    web.RECIPES[:] = web.RECIPES[:old_len]
