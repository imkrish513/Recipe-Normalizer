"""Download recipe pages.

We check robots.txt before fetching and skip pages the site disallows.
Many recipe sites block bots, so a blocked page returns None instead of
raising, and the caller can move on to the next URL.
"""

from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests

USER_AGENT = "RecipeNormalizer/0.1 (course project)"
TIMEOUT = 10


def allowed_by_robots(url):
    parts = urlparse(url)
    robots = RobotFileParser()
    robots.set_url(f"{parts.scheme}://{parts.netloc}/robots.txt")
    try:
        robots.read()
    except OSError:
        # No robots.txt we can read: treat the page as allowed.
        return True
    return robots.can_fetch(USER_AGENT, url)


def fetch_html(url):
    """Return the page HTML, or None if blocked or the request failed."""
    if not allowed_by_robots(url):
        print(f"skipped (robots.txt): {url}")
        return None
    try:
        response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT)
    except requests.RequestException as error:
        print(f"failed: {url} ({error})")
        return None
    if response.status_code != 200:
        print(f"failed: {url} (HTTP {response.status_code})")
        return None
    return response.text
