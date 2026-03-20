"""MangaDex scraper — uses their public REST API."""
import re
import httpx

API = "https://api.mangadex.org"


def can_handle(url: str) -> bool:
    return "mangadex.org" in url


async def scrape(url: str) -> dict:
    # Extract manga UUID from URL like /title/uuid or /title/uuid/slug
    match = re.search(r"/title/([0-9a-f-]{36})", url)
    if not match:
        raise ValueError("Could not extract MangaDex manga ID from URL")

    manga_id = match.group(1)

    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(
            f"{API}/manga/{manga_id}",
            params={"includes[]": ["cover_art"]},
        )
        r.raise_for_status()
        data = r.json()["data"]

    attrs = data["attributes"]

    # Name: prefer English, fall back to first available
    titles = attrs.get("title", {})
    name = titles.get("en") or next(iter(titles.values()), "Unknown")

    # Genres from tags
    genres = [
        tag["attributes"]["name"].get("en", "")
        for tag in attrs.get("tags", [])
        if tag["attributes"]["group"] == "genre"
    ]

    # Cover image
    image = ""
    for rel in data.get("relationships", []):
        if rel["type"] == "cover_art":
            filename = rel["attributes"]["fileName"]
            image = f"https://uploads.mangadex.org/covers/{manga_id}/{filename}.512.jpg"
            break

    return {
        "name": name,
        "genres": genres,
        "link": url,
        "image": image,
    }
