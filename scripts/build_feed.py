#!/usr/bin/env python3
"""Build an RSS 2.0 feed from Tarikhology's public article library.

Only publishes article titles, links and short page descriptions. It does not
copy article bodies. The library is the authoritative list of public essays.
"""
from __future__ import annotations

import html
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

BASE = "https://tarikhology.co.uk"
LIBRARY = BASE + "/library"
OUTPUT = "feed.xml"
HEADERS = {
    "User-Agent": "TarikhologyRSSBot/1.0 (+https://github.com/zaidkhan005/tarikhology-rss)"
}
EXCLUDED = {
    "/library", "/about", "/contact", "/privacy-policy",
    "/terms-of-service", "/events", "/listen", "/watch",
}
TRACKING = re.compile(r"\s*(?:Read the essay|Read essay|Read it now!?|Read more|→)\\s*$", re.I)


def clean(value: str) -> str:
    value = html.unescape(value or "")
    return re.sub(r"\s+", " ", value).strip()


def get_soup(url: str) -> BeautifulSoup:
    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def discover_articles() -> list[dict[str, str]]:
    soup = get_soup(LIBRARY)
    found: dict[str, dict[str, str]] = {}

    # Keep discovery inside the page's main content. Scanning the whole HTML
    # also picks up global navigation links and unrelated site pages.
    content_root = soup.find("main") or soup
    for anchor in content_root.find_all("a", href=True):
        absolute = urljoin(BASE, anchor["href"].strip())
        parsed = urlparse(absolute)
        path = parsed.path.rstrip("/") or "/"

        if parsed.netloc not in {"tarikhology.co.uk", "www.tarikhology.co.uk"}:
            continue
        if path in EXCLUDED or path == "/" or path.startswith(("/tag/", "/category/")):
            continue
        if parsed.query or parsed.fragment:
            continue

        # Library cards link directly to essay pages. Keep only same-site,
        # single-segment essay slugs and de-duplicate navigation/card links.
        segments = [part for part in path.split("/") if part]
        if len(segments) != 1:
            continue

        label = clean(anchor.get_text(" ", strip=True))
        label = TRACKING.sub("", label).strip(" —-")
        if not label or len(label) < 5:
            continue
        found.setdefault(path, {"url": BASE + path, "label": label})

    articles: list[dict[str, str]] = []
    for item in found.values():
        try:
            page = get_soup(item["url"])
            heading = page.find("h1")
            if heading:
                title = clean(heading.get_text(" ", strip=True))
            else:
                title_tag = page.find("title")
                title = clean(title_tag.get_text(" ", strip=True)) if title_tag else item["label"]
            title = re.sub(r"\s*[|–—-]\\s*Tarikhology\\s*$", "", title, flags=re.I).strip()

            description = ""
            meta = page.find("meta", attrs={"name": "description"})
            if meta and meta.get("content"):
                description = clean(meta["content"])
            if not description:
                meta = page.find("meta", attrs={"property": "og:description"})
                if meta and meta.get("content"):
                    description = clean(meta["content"])
            articles.append({
                "title": title or item["label"],
                "url": item["url"],
                "description": description[:500],
            })
        except requests.RequestException as exc:
            print(f"Warning: couldn't fetch {item['url']}: {exc}", file=sys.stderr)
            articles.append({
                "title": item["label"],
                "url": item["url"],
                "description": "",
            })

    if not articles:
        raise RuntimeError("No article links found on the Tarikhology library page; refusing to publish an empty feed.")
    print("Discovered article URLs:", ", ".join(article["url"] for article in articles))
    return articles


def build_feed(articles: list[dict[str, str]]) -> None:
    rss = ET.Element("rss", {"version": "2.0"})
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = "Tarikhology — Free Islamic History Essays"
    ET.SubElement(channel, "link").text = LIBRARY
    ET.SubElement(channel, "description").text = (
        "New and existing free essays from Tarikhology's public library. "
        "This feed lists article titles, links and short descriptions; "
        "articles remain hosted on Tarikhology."
    )
    ET.SubElement(channel, "language").text = "en-gb"
    ET.SubElement(channel, "lastBuildDate").text = datetime.now(timezone.utc).strftime(
        "%a, %d %b %Y %H:%M:%S +0000"
    )
    ET.SubElement(channel, "generator").text = "Tarikhology RSS bridge"

    for article in articles:
        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = article["title"]
        ET.SubElement(item, "link").text = article["url"]
        ET.SubElement(item, "guid", {"isPermaLink": "true"}).text = article["url"]
        if article["description"]:
            ET.SubElement(item, "description").text = article["description"]

    tree = ET.ElementTree(rss)
    ET.indent(tree, space="  ")
    tree.write(OUTPUT, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    items = discover_articles()
    build_feed(items)
    print(f"Built {OUTPUT} with {len(items)} Tarikhology library entries.")
