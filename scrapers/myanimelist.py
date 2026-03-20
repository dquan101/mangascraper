"""MyAnimeList manga scraper."""
import httpx
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def can_handle(url: str) -> bool:
    return "myanimelist.net/manga" in url


async def scrape(url: str) -> dict:
    async with httpx.AsyncClient(timeout=15, headers=HEADERS, follow_redirects=True) as client:
        r = await client.get(url)
        r.raise_for_status()

    soup = BeautifulSoup(r.text, "lxml")

    # Name
    name_tag = soup.select_one("h1.title-name strong") or soup.select_one("h1[itemprop='name']")
    name = name_tag.get_text(strip=True) if name_tag else ""

    # Image
    img_tag = soup.select_one("img[itemprop='image']") or soup.select_one(".leftside img")
    image = img_tag["src"] if img_tag and img_tag.get("src") else ""

    # Genres
    genres = [
        a.get_text(strip=True)
        for a in soup.select("span[itemprop='genre']")
    ]

    return {
        "name": name,
        "genres": genres,
        "link": url,
        "image": image,
    }
