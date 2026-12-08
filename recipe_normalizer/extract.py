import hashlib
import html
import json
import re
import time
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

USER_AGENT = "RecipeNormalizer/0.1 (CS410 project)"
CACHE_DIR = Path(".cache")
ROBOTS_CACHE = {}

STEP_HEADERS = ("instruction", "direction", "method", "preparation", "steps")

# common wordpress recipe plugins: (ingredients, steps, title)
PLUGIN_SELECTORS = [
    (".wprm-recipe-ingredient", ".wprm-recipe-instruction-text", ".wprm-recipe-name"),
    (".tasty-recipes-ingredients li", ".tasty-recipes-instructions li", ".tasty-recipes-title"),
    (".mv-create-ingredients li", ".mv-create-instructions li", ".mv-create-title"),
    (".ingredients li", ".instructions li", ""),
]


def is_url(src):
    return src.startswith("http://") or src.startswith("https://")


def cache_file(url):
    h = hashlib.sha1(url.encode()).hexdigest()
    return CACHE_DIR / f"{h}.html"


def check_robots(url):
    p = urlparse(url)
    site = f"{p.scheme}://{p.netloc}"
    if site not in ROBOTS_CACHE:
        rp = RobotFileParser()
        rp.set_url(f"{site}/robots.txt")
        try:
            rp.read()
        except OSError:
            rp = None
        ROBOTS_CACHE[site] = rp
    if ROBOTS_CACHE[site] is None:
        return True
    return ROBOTS_CACHE[site].can_fetch(USER_AGENT, url)


def fetch_html(src, use_cache=True):
    if not is_url(src):
        p = Path(src)
        if not p.exists():
            print(f"file not found: {src}")
            return None
        return p.read_text(encoding="utf-8", errors="replace")

    cached = cache_file(src)
    if use_cache and cached.exists():
        return cached.read_text(encoding="utf-8")

    if not check_robots(src):
        print(f"blocked by robots.txt: {src}")
        return None

    resp = None
    for attempt in range(2):
        try:
            resp = requests.get(src, headers={"User-Agent": USER_AGENT}, timeout=10)
        except requests.RequestException as e:
            print(f"request failed: {src} ({e})")
            return None
        if resp.status_code in (429, 503) and attempt == 0:
            time.sleep(5)
            continue
        break

    if resp.status_code != 200:
        print(f"HTTP {resp.status_code} for {src}")
        return None

    CACHE_DIR.mkdir(exist_ok=True)
    cached.write_text(resp.text, encoding="utf-8")
    return resp.text


def clean(txt):
    txt = " ".join(html.unescape(str(txt)).split())
    txt = re.sub(r"\s+([,.;:)])", r"\1", txt)
    return txt.replace("( ", "(")


def get_text(tag):
    if not tag:
        return ""
    return clean(tag.get_text(" "))


def extract_recipe(page_html, url=""):
    soup = BeautifulSoup(page_html, "html.parser")

    for parser in [parse_jsonld, parse_microdata, parse_plugins, parse_headings]:
        recipe = parser(soup)
        if recipe:
            if not recipe["title"]:
                h1 = soup.find("h1")
                if h1:
                    recipe["title"] = get_text(h1)
                elif soup.title and soup.title.string:
                    recipe["title"] = clean(soup.title.string)
            recipe["url"] = url
            return recipe
    return None


def find_recipe_obj(data):
    if isinstance(data, list):
        for item in data:
            res = find_recipe_obj(item)
            if res:
                return res
        return None
    if not isinstance(data, dict):
        return None

    t = data.get("@type")
    if t == "Recipe" or (isinstance(t, list) and "Recipe" in t):
        return data
    if "@graph" in data:
        return find_recipe_obj(data["@graph"])
    return None


def parse_steps_data(raw):
    if isinstance(raw, str):
        txt = BeautifulSoup(raw, "html.parser").get_text("\n")
        return [clean(x) for x in txt.split("\n") if clean(x)]
    if isinstance(raw, dict):
        raw = [raw]

    steps = []
    for item in raw:
        if isinstance(item, str):
            steps.append(clean(item))
        elif isinstance(item, dict):
            if item.get("@type") == "HowToSection":
                steps.extend(parse_steps_data(item.get("itemListElement", [])))
            else:
                steps.append(clean(item.get("text", "")))
    return [s for s in steps if s]


def parse_jsonld(soup):
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or "", strict=False)
        except json.JSONDecodeError:
            continue
        node = find_recipe_obj(data)
        if not node:
            continue
        raw_ings = node.get("recipeIngredient") or node.get("ingredients") or []
        if isinstance(raw_ings, str):
            raw_ings = [raw_ings]
        ings = [clean(i) for i in raw_ings if clean(i)]
        if not ings:
            continue
        return {
            "title": clean(node.get("name", "")),
            "ingredients": ings,
            "steps": parse_steps_data(node.get("recipeInstructions", [])),
            "source": "json-ld",
        }
    return None


def parse_microdata(soup):
    ing_tags = soup.find_all(itemprop=["recipeIngredient", "ingredients"])
    if not ing_tags:
        return None

    steps = []
    for tag in soup.find_all(itemprop="recipeInstructions"):
        lis = tag.find_all("li")
        if lis:
            for li in lis:
                steps.append(get_text(li))
        else:
            steps.append(get_text(tag))

    scope = soup.find(itemtype=re.compile("schema.org/Recipe"))
    name_tag = scope.find(itemprop="name") if scope else None
    return {
        "title": get_text(name_tag),
        "ingredients": [get_text(t) for t in ing_tags if get_text(t)],
        "steps": [s for s in steps if s],
        "source": "microdata",
    }


def parse_plugins(soup):
    for ing_sel, step_sel, title_sel in PLUGIN_SELECTORS:
        ings = [get_text(t) for t in soup.select(ing_sel) if get_text(t)]
        if not ings:
            continue
        title_tag = soup.select_one(title_sel) if title_sel else None
        steps = [get_text(t) for t in soup.select(step_sel) if get_text(t)]
        return {
            "title": get_text(title_tag),
            "ingredients": ings,
            "steps": steps,
            "source": "plugin",
        }
    return None


def inside_comments(tag):
    for p in tag.parents:
        cls = " ".join(p.get("class", []) or [])
        pid = p.get("id") or ""
        if "comment" in (cls + " " + pid).lower():
            return True
    return False


def find_list_under_heading(soup, keywords):
    for h in soup.find_all(["h2", "h3", "h4", "strong"]):
        txt = h.get_text().lower().strip()
        # skip long sentences or anything inside comment sections
        if len(txt) > 40 or inside_comments(h):
            continue
        if any(k in txt for k in keywords):
            ul = h.find_next(["ul", "ol"])
            if ul and not inside_comments(ul):
                return [get_text(li) for li in ul.find_all("li") if get_text(li)]
    return []


def parse_headings(soup):
    ings = find_list_under_heading(soup, ("ingredient",))
    if not ings:
        return None
    h1 = soup.find("h1")
    return {
        "title": get_text(h1),
        "ingredients": ings,
        "steps": find_list_under_heading(soup, STEP_HEADERS),
        "source": "headings",
    }


def extract_from_text(text, title=""):
    section = None
    ings = []
    steps = []

    for raw_line in text.splitlines():
        line = clean(raw_line)
        if not line:
            continue
        low = line.lower().rstrip(":")
        if low.startswith("ingredient"):
            section = "ings"
        elif any(low.startswith(w) for w in STEP_HEADERS):
            section = "steps"
        elif section == "ings":
            ings.append(line)
        elif section == "steps":
            step = re.sub(r"^(?:step\s*)?\d+[.):]\s*", "", line, flags=re.IGNORECASE)
            steps.append(step)
        elif not title:
            title = line

    if not ings:
        return None
    return {
        "title": title,
        "ingredients": ings,
        "steps": steps,
        "source": "text",
        "url": "",
    }
