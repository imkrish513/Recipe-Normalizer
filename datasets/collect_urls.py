"""Build datasets/urls.txt: a fixed random sample of recipe URLs per site.

    python -m datasets.collect_urls

Only sites whose robots.txt allows our user agent and that answer
automated requests are listed (checked December 2026). Sites we tried that
disallow bots or return HTTP 403 are listed at the bottom for the report.
The sample uses a fixed seed, so re-running gives the same URLs as long
as the sitemaps haven't changed.
"""

from pathlib import Path

from recipe_normalizer.sitemap import collect_urls

PER_SITE = 55

# (sitemap, child sitemaps to follow, page URLs to keep, page URLs to drop)
SITES = [
    ("https://minimalistbaker.com/sitemap_index.xml", r"post-sitemap", r"", r""),
    ("https://www.loveandlemons.com/sitemap.xml", r"post-sitemap", r"", r""),
    ("https://www.recipetineats.com/sitemap_index.xml", r"post-sitemap", r"", r""),
    ("https://pinchofyum.com/sitemap_index.xml", r"post-sitemap", r"", r""),
    ("https://www.bbcgoodfood.com/sitemap.xml", r"2026-Q[1-4]-recipe", r"/recipes/[a-z0-9-]+$", r"/collection/|/us/"),
    ("https://www.food.com/sitemap.xml", r"sitemap-[12]\.xml", r"/recipe/[a-z0-9-]+-\d+$", r""),
]

# Tried and skipped: robots.txt disallows our user agent.
BLOCKED_BY_ROBOTS = [
    "budgetbytes.com", "sallysbakingaddiction.com", "cookieandkate.com", "thewoksoflife.com",
    "skinnytaste.com", "onceuponachef.com", "inspiredtaste.net", "gimmesomeoven.com",
    "downshiftology.com", "justonecookbook.com",
]
# Tried and skipped: answers automated requests with HTTP 403.
BLOCKED_BY_403 = ["seriouseats.com", "simplyrecipes.com"]


def main():
    urls = []
    for sitemap, child, include, exclude in SITES:
        found = collect_urls(sitemap, child, include, exclude, limit=PER_SITE)
        print(f"{len(found):3} urls from {sitemap}")
        urls += found
    out = Path(__file__).parent / "urls.txt"
    out.write_text("\n".join(urls) + "\n")
    print(f"wrote {len(urls)} urls to {out}")


if __name__ == "__main__":
    main()
