from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl
from scrapers import mangadex, myanimelist, generic

app = FastAPI(title="Manga Scraper API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict to your domain in production
    allow_methods=["*"],
    allow_headers=["*"],
)

SCRAPERS = [mangadex, myanimelist, generic]  # priority order, generic is fallback


class ScrapeRequest(BaseModel):
    url: HttpUrl


class ScrapeResult(BaseModel):
    name: str
    genres: list[str]
    link: str
    image: str


@app.post("/scrape", response_model=ScrapeResult)
async def scrape(body: ScrapeRequest):
    url = str(body.url)
    for scraper in SCRAPERS:
        if scraper.can_handle(url):
            try:
                result = await scraper.scrape(url)
                return result
            except Exception as e:
                raise HTTPException(status_code=422, detail=str(e))
    raise HTTPException(status_code=422, detail="No scraper available for this URL")


@app.get("/health")
async def health():
    return {"status": "ok"}
