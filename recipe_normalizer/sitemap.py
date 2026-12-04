"""Collect recipe URLs from a site's sitemap.

Sites list their pages in sitemap XML files (named in robots.txt). A
sitemap is either a list of page URLs or an index of more sitemaps, and
some are gzipped. We walk them and keep page URLs that match a pattern.
"""

import gzip
import random
import re

import requests

from .fetch import USER_AGENT, TIMEOUT

LOC_RE = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>")


def read_sitemap(url):
    response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT)
    response.raise_for_status()
    body = response.content
    if body[:2] == b"\x1f\x8b":  # gzip magic bytes
        body = gzip.decompress(body)
    text = body.decode("utf-8", errors="replace")
    return "<sitemapindex" in text, LOC_RE.findall(text)


def collect_urls(sitemap_url, child_filter="", include="", exclude="", limit=50, seed=0):
    """Return up to `limit` page URLs, sampled at random with a fixed seed.

    child_filter: only follow child sitemaps whose URL matches this regex.
    include / exclude: keep page URLs that match include and don't match exclude.
    """
    pages = []
    queue = [sitemap_url]
    while queue:
        is_index, locs = read_sitemap(queue.pop(0))
        if is_index:
            queue += [loc for loc in locs if re.search(child_filter, loc)]
        else:
            pages += [loc for loc in locs
                      if re.search(include, loc) and not (exclude and re.search(exclude, loc))]
    pages = sorted(set(pages))
    random.Random(seed).shuffle(pages)
    return pages[:limit]
