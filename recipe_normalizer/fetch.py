"""Download recipe pages.

We check robots.txt before fetching and skip pages the site disallows.
Many recipe sites block bots (HTTP 403), so a blocked page returns None
instead of raising, and the caller moves on. For those sites, save the
page from your browser and pass the saved .html file instead of the URL.

Downloaded pages are cached in .cache/ so re-running doesn't hit the site again.
"""

import hashlib
import time
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests

USER_AGENT = "RecipeNormalizer/0.1 (course project)"
TIMEOUT = 10
CACHE_DIR = Path(".cache")
RETRY_STATUSES = (429, 503)


def is_url(source):
    return source.startswith("http://") or source.startswith("https://")


ROBOTS = {}  # site -> parsed robots.txt (None if it couldn't be read)


def allowed_by_robots(url):
    parts = urlparse(url)
    site = f"{parts.scheme}://{parts.netloc}"
    if site not in ROBOTS:
        robots = RobotFileParser()
        robots.set_url(f"{site}/robots.txt")
        try:
            robots.read()
        except OSError:
            robots = None
        ROBOTS[site] = robots
    if ROBOTS[site] is None:
        # No robots.txt we can read: treat the page as allowed.
        return True
    return ROBOTS[site].can_fetch(USER_AGENT, url)


def cache_path(url):
    return CACHE_DIR / (hashlib.sha1(url.encode()).hexdigest() + ".html")


def fetch_html(source, use_cache=True):
    """Return HTML for a URL or a local file path, or None if it can't be read."""
    if not is_url(source):
        path = Path(source)
        if not path.exists():
            print(f"no such file: {source}")
            return None
        return path.read_text(encoding="utf-8", errors="replace")

    cached = cache_path(source)
    if use_cache and cached.exists():
        return cached.read_text(encoding="utf-8")

    if not allowed_by_robots(source):
        print(f"skipped (robots.txt): {source}")
        return None

    for attempt in range(2):
        try:
            response = requests.get(source, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT)
        except requests.RequestException as error:
            print(f"failed: {source} ({error})")
            return None
        if response.status_code in RETRY_STATUSES and attempt == 0:
            time.sleep(5)  # rate limited: wait once and try again
            continue
        break

    if response.status_code != 200:
        hint = " - site blocks scripts; save the page and pass the file" if response.status_code == 403 else ""
        print(f"failed: {source} (HTTP {response.status_code}){hint}")
        return None

    CACHE_DIR.mkdir(exist_ok=True)
    cached.write_text(response.text, encoding="utf-8")
    return response.text
