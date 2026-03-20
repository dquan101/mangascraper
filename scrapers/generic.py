"""Generic scraper — works on most manga sites via Open Graph tags,
JSON-LD structured data, and common CSS patterns."""
import json
import re
import httpx
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}

# Site-specific CSS selectors: (name, genres, image)
SITE_SELECTORS = {
    "mangakakalot.com": {
        "name": ["h1"],
        "genres": [".manga-info-text li:nth-child(8) a", ".manga_info-header li a"],
        "image": [".manga-info-pic img", ".manga_info-picture img"],
    },
    "manganato.com": {
        "name": ["h1"],
        "genres": [".variations-tableInfo a[href*='genre']"],
        "image": [".story-info-left img"],
    },
    "mangafire.to": {
        "name": ["h1.manga-name", "h1"],
        "genres": [".genres a"],
        "image": [".cover img", ".poster img"],
    },
    "bato.to": {
        "name": ["h3.item-title a", "h1"],
        "genres": [".attr-item a[href*='genre']"],
        "image": [".detail-set img", "img.img-fluid"],
    },
    "mangaplus.shueisha.co.jp": {
        "name": [".TitleDetailHeader-module_title__IfAQq", "h1"],
        "genres": [],
        "image": [".TitleDetailHeader-module_thumbnail__3RRlb img"],
    },
}


def _match_site(url: str) -> dict | None:
    for domain, selectors in SITE_SELECTORS.items():
        if domain in url:
            return selectors
    return None


def _og(soup: BeautifulSoup, prop: str) -> str:
    tag = soup.find("meta", property=f"og:{prop}") or soup.find("meta", attrs={"name": f"og:{prop}"})
    return tag["content"].strip() if tag and tag.get("content") else ""


def _jsonld_genres(soup: BeautifulSoup) -> list[str]:
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or "")
            if isinstance(data, list):
                data = data[0]
            genres = data.get("genre", [])
            if isinstance(genres, str):
                genres = [g.strip() for g in genres.split(",")]
            if genres:
                return [g for g in genres if g]
        except (json.JSONDecodeError, AttributeError):
            pass
    return []


def _meta_keywords_genres(soup: BeautifulSoup) -> list[str]:
    tag = soup.find("meta", attrs={"name": "keywords"})
    if tag and tag.get("content"):
        return [k.strip() for k in tag["content"].split(",") if k.strip()]
    return []


def can_handle(_url: str) -> bool:
    return True  # fallback for everything


async def scrape(url: str) -> dict:
    async with httpx.AsyncClient(timeout=15, headers=HEADERS, follow_redirects=True) as client:
        r = await client.get(url)
        r.raise_for_status()

    soup = BeautifulSoup(r.text, "lxml")
    selectors = _match_site(url)

    # --- Name ---
    name = ""
    if selectors:
        for sel in selectors["name"]:
            tag = soup.select_one(sel)
            if tag:
                name = tag.get_text(strip=True)
                break
    if not name:
        name = _og(soup, "title")
    if not name:
        title_tag = soup.find("title")
        if title_tag:
            name = re.split(r"[|\-–—]", title_tag.get_text())[0].strip()

    # --- Image ---
    image = ""
    if selectors:
        for sel in selectors["image"]:
            tag = soup.select_one(sel)
            if tag:
                image = tag.get("src") or tag.get("data-src") or ""
                if image:
                    break
    if not image:
        image = _og(soup, "image")

    # --- Genres ---
    genres: list[str] = []
    if selectors and selectors["genres"]:
        for sel in selectors["genres"]:
            tags = soup.select(sel)
            if tags:
                genres = [t.get_text(strip=True) for t in tags]
                break
    if not genres:
        genres = _jsonld_genres(soup)
    if not genres:
        genres = _meta_keywords_genres(soup)

    # Resolve relative image URLs
    if image and image.startswith("/"):
        from urllib.parse import urlparse
        parsed = urlparse(url)
        image = f"{parsed.scheme}://{parsed.netloc}{image}"

    return {
        "name": name,
        "genres": genres,
        "link": url,
        "image": image,
    }
