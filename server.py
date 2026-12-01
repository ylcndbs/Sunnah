"""Sunnah.com arama araci - Claude icin MCP sunucusu."""
import os
import re

import httpx
from bs4 import BeautifulSoup
from mcp.server.fastmcp import FastMCP

BASE = "https://sunnah.com"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; SunnahSearchMCP/1.0; kisisel kullanim)"}

mcp = FastMCP(
    "sunnah-search",
    host="0.0.0.0",
    port=int(os.environ.get("PORT", 8000)),
)


def _text(node):
    return re.sub(r"\s+", " ", node.get_text(" ", strip=True)) if node else ""


def _parse_hadiths(html: str, limit: int):
    soup = BeautifulSoup(html, "html.parser")
    results = []
    for box in soup.select("div.actualHadithContainer")[:limit]:
        link = ""
        for a in box.find_all("a", href=True):
            if re.match(r"^/[a-z0-9]+:[\w.]+$", a["href"]):
                link = BASE + a["href"]
                break
        results.append(
            {
                "anlatici": _text(box.select_one(".hadith_narrated")),
                "ingilizce": _text(box.select_one(".text_details")) or _text(box.select_one(".english_hadith_full")),
                "arapca": _text(box.select_one(".arabic_hadith_full")) or _text(box.select_one(".arabic_text_details")),
                "kaynak": _text(box.select_one(".hadith_reference")) or _text(box.select_one(".hadith_reference_sticky")),
                "baglanti": link,
            }
        )
    return results


@mcp.tool()
async def search_hadith(query: str, limit: int = 5) -> str:
    """sunnah.com'da hadis arar. Arama Ingilizce kelimelerle veya Arapca ile yapilabilir
    (ornek: 'intention', 'prayer in congregation', 'إنما الأعمال بالنيات').
    limit: kac sonuc dondurulecegi (1-10)."""
    limit = max(1, min(limit, 10))
    async with httpx.AsyncClient(headers=HEADERS, timeout=20, follow_redirects=True) as client:
        r = await client.get(f"{BASE}/search", params={"q": query})
    if r.status_code != 200:
        return f"Arama basarisiz oldu (HTTP {r.status_code})."
    items = _parse_hadiths(r.text, limit)
    if not items:
        # Yedek: sayfa yapisi degismis olabilir, ham metni Claude'a ver.
        raw = _text(BeautifulSoup(r.text, "html.parser"))[:4000]
        return f"Sonuc ayristirilamadi. Sayfa metni:\n{raw}\n\nBaglanti: {BASE}/search?q={query}"
    out = []
    for i, h in enumerate(items, 1):
        out.append(
            f"[{i}] {h['kaynak']}\n{h['anlatici']}\n{h['ingilizce']}\n\nArapca: {h['arapca']}\nBaglanti: {h['baglanti']}"
        )
    return "\n\n---\n\n".join(out)


@mcp.tool()
async def get_hadith(collection: str, number: str) -> str:
    """Belirli bir hadisi getirir. collection: bukhari, muslim, nasai, abudawud,
    tirmidhi, ibnmajah, malik, riyadussalihin, nawawi40 gibi. number: hadis numarasi."""
    url = f"{BASE}/{collection}:{number}"
    async with httpx.AsyncClient(headers=HEADERS, timeout=20, follow_redirects=True) as client:
        r = await client.get(url)
    if r.status_code != 200:
        return f"Hadis bulunamadi (HTTP {r.status_code}): {url}"
    items = _parse_hadiths(r.text, 1)
    if not items:
        return f"Ayristirilamadi. Dogrudan bakin: {url}"
    h = items[0]
    return f"{h['kaynak']}\n{h['anlatici']}\n{h['ingilizce']}\n\nArapca: {h['arapca']}\nBaglanti: {url}"


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
