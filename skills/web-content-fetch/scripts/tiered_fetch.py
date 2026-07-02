"""Tiered web page fetcher: plain request -> browser headers -> scraping API.

Standard library only. Prints the full extracted page text (or raw HTML
with --raw); exits non-zero if every tier fails.

Tier 3 is optional and driven entirely by placeholder environment
variables -- set these to use an external unblocker/rendering provider:

    SCRAPER_API_URL    e.g. https://api.example-scraper.com/unlock
    SCRAPER_API_TOKEN  bearer token for that provider (never hardcode)

The provider is expected to accept POST {"url": "..."} and return the
rendered page body. Adjust `fetch_via_api` for your provider's schema.
"""

from __future__ import annotations

import argparse
import gzip
import io
import json
import os
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser

BROWSER_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/124.0 Safari/537.36"),
    "Accept": ("text/html,application/xhtml+xml,application/xml;q=0.9,"
               "*/*;q=0.8"),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip",
}


class TextExtractor(HTMLParser):
    """Strip tags; drop script/style/noscript contents; keep visible text."""

    SKIP = {"script", "style", "noscript", "template"}

    def __init__(self):
        super().__init__()
        self._skip_depth = 0
        self.chunks: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skip_depth += 1

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip_depth:
            self._skip_depth -= 1

    def handle_data(self, data):
        if not self._skip_depth and data.strip():
            self.chunks.append(data.strip())


def html_to_text(html: str) -> str:
    parser = TextExtractor()
    parser.feed(html)
    return "\n".join(parser.chunks)


def _read_response(resp) -> str:
    body = resp.read()
    if resp.headers.get("Content-Encoding") == "gzip":
        body = gzip.GzipFile(fileobj=io.BytesIO(body)).read()
    charset = resp.headers.get_content_charset() or "utf-8"
    return body.decode(charset, errors="replace")


def fetch_plain(url: str, timeout: int) -> str:
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return _read_response(resp)


def fetch_browser_profile(url: str, timeout: int) -> str:
    req = urllib.request.Request(url, headers=BROWSER_HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return _read_response(resp)


def fetch_via_api(url: str, timeout: int) -> str:
    api_url = os.environ.get("SCRAPER_API_URL")
    token = os.environ.get("SCRAPER_API_TOKEN")
    if not api_url or not token:
        raise RuntimeError(
            "tier 3 skipped: set SCRAPER_API_URL and SCRAPER_API_TOKEN to "
            "escalate to a scraping/unblocker provider")
    req = urllib.request.Request(
        api_url,
        data=json.dumps({"url": url}).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return _read_response(resp)


TIERS = (
    ("tier 1: plain request", fetch_plain),
    ("tier 2: browser-profile request", fetch_browser_profile),
    ("tier 3: scraping API", fetch_via_api),
)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("url")
    ap.add_argument("--raw", action="store_true", help="print raw HTML")
    ap.add_argument("--out", help="write output to a file instead of stdout")
    ap.add_argument("--timeout", type=int, default=30)
    args = ap.parse_args()

    html = None
    for label, fetcher in TIERS:
        try:
            html = fetcher(args.url, args.timeout)
            print(f"[ok] {label}", file=sys.stderr)
            break
        except (urllib.error.URLError, urllib.error.HTTPError,
                RuntimeError, TimeoutError, OSError) as exc:
            print(f"[--] {label} failed: {exc}", file=sys.stderr)

    if html is None:
        print("all tiers failed", file=sys.stderr)
        return 1

    output = html if args.raw else html_to_text(html)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(output)
        print(f"[ok] wrote {len(output)} chars to {args.out}", file=sys.stderr)
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
