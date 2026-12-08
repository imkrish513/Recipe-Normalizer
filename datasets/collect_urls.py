import gzip
import random
import re
from pathlib import Path

import requests

from recipe_normalizer.extract import USER_AGENT

PER_SITE = 55
LOC_RE = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>")

# (sitemap url, child sitemap filter, url include regex, url exclude regex)
SITES = [
    ("https://minimalistbaker.com/sitemap_index.xml", r"post-sitemap", r"", r""),
    ("https://www.loveandlemons.com/sitemap.xml", r"post-sitemap", r"", r""),
    ("https://www.recipetineats.com/sitemap_index.xml", r"post-sitemap", r"", r""),
    ("https://pinchofyum.com/sitemap_index.xml", r"post-sitemap", r"", r""),
    ("https://www.bbcgoodfood.com/sitemap.xml", r"2026-Q[1-4]-recipe", r"/recipes/[a-z0-9-]+$", r"/collection/|/us/"),
    ("https://www.food.com/sitemap.xml", r"sitemap-[12]\.xml", r"/recipe/[a-z0-9-]+-\d+$", r""),
]

# tested sites that block our scraper via robots.txt or 403
BLOCKED_BY_ROBOTS = [
    "budgetbytes.com", "sallysbakingaddiction.com", "cookieandkate.com", "thewoksoflife.com",
    "skinnytaste.com", "onceuponachef.com", "inspiredtaste.net", "gimmesomeoven.com",
    "downshiftology.com", "justonecookbook.com",
]
BLOCKED_BY_403 = ["seriouseats.com", "simplyrecipes.com"]


def read_sitemap(url):
    resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=10)
    resp.raise_for_status()
    raw = resp.content
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    txt = raw.decode("utf-8", errors="replace")
    return "<sitemapindex" in txt, LOC_RE.findall(txt)


def collect_urls(sitemap_url, child_filter="", include="", exclude="", limit=50, seed=0):
    pages = []
    queue = [sitemap_url]
    while queue:
        is_index, locs = read_sitemap(queue.pop(0))
        if is_index:
            for loc in locs:
                if re.search(child_filter, loc):
                    queue.append(loc)
        else:
            for loc in locs:
                if re.search(include, loc) and not (exclude and re.search(exclude, loc)):
                    pages.append(loc)
    pages = sorted(set(pages))
    random.Random(seed).shuffle(pages)
    return pages[:limit]


def main():
    urls = []
    for sitemap, child, inc, exc in SITES:
        found = collect_urls(sitemap, child, inc, exc, limit=PER_SITE)
        print(f"{len(found)} urls from {sitemap}")
        urls.extend(found)
    out = Path(__file__).parent / "urls.txt"
    out.write_text("\n".join(urls) + "\n")
    print(f"wrote {len(urls)} urls to {out}")


if __name__ == "__main__":
    main()

