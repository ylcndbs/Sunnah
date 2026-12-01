"""Waqfeya (المكتبة الوقفية) kitap arama araci - Claude icin MCP sunucusu."""
import os
import re

import httpx
from bs4 import BeautifulSoup
from mcp.server.fastmcp import FastMCP

BASE = "https://waqfeya.net"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; WaqfeyaSearchMCP/1.0; kisisel kullanim)"}
BOOK_LINK = re.compile(r"/books/[^/?#]+-[0-9a-f]{32}$")

# Sitenin arama adresi kesin bilinmiyor; sirayla denenir.
# Kesin adresi ogrenince sadece bu listeyi guncellemek yeterli.
SEARCH_CANDIDATES = [
    ("/books", "q"),
    ("/books", "search"),
    ("/books", "query"),
    ("/search", "q"),
    ("/search", "query"),
]

mcp = FastMCP(
    "waqfeya-search",
    host="0.0.0.0",
    port=int(os.environ.get("PORT", 8000)),
)


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def _parse_books(html: str, limit: int):
    soup = BeautifulSoup(html, "html.parser")
    seen, items = set(), []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if not BOOK_LINK.search(href):
            continue
        url = href if href.startswith("http") else BASE + href
        if url in seen:
            continue
        seen.add(url)
        items.append({"ozet": _clean(a.get_text(" ", strip=True)), "baglanti": url})
        if len(items) >= limit:
            break
    return items


@mcp.tool()
async def search_books(query: str, limit: int = 5) -> str:
    """waqfeya.net (المكتبة الوقفية) kutuphanesinde kitap arar. Arapca baslik, yazar
    veya konu ile arama yapilir (ornek: 'تفسير', 'ابن تيمية'). limit: 1-15 sonuc."""
    limit = max(1, min(limit, 15))
    tried = []
    async with httpx.AsyncClient(headers=HEADERS, timeout=25, follow_redirects=True) as client:
        base_r = await client.get(f"{BASE}/books")
        baseline = {i["baglanti"] for i in _parse_books(base_r.text, 50)}
        for path, param in SEARCH_CANDIDATES:
            r = await client.get(f"{BASE}{path}", params={param: query})
            tried.append(str(r.url))
            if r.status_code != 200:
                continue
            items = _parse_books(r.text, limit)
            # Varsayilan listeyle ayniysa arama parametresi ise yaramamis demektir.
            if items and {i["baglanti"] for i in items} != baseline:
                return "\n\n".join(f"[{n}] {i['ozet']}\n{i['baglanti']}" for n, i in enumerate(items, 1))
    return (
        "Sonuc bulunamadi veya sitenin arama adresi taninmadi. Denenen adresler:\n"
        + "\n".join(tried)
        + f"\n\nSiteyi dogrudan acin: {BASE}/books"
    )


@mcp.tool()
async def get_book(url: str) -> str:
    """Bir kitabin detay sayfasini getirir (aciklama, yazar, indirme baglantilari).
    url: search_books sonucundaki https://waqfeya.net/books/... baglantisi."""
    if not url.startswith(BASE + "/"):
        return "Yalnizca waqfeya.net adresleri desteklenir."
    async with httpx.AsyncClient(headers=HEADERS, timeout=25, follow_redirects=True) as client:
        r = await client.get(url)
    if r.status_code != 200:
        return f"Sayfa acilamadi (HTTP {r.status_code}): {url}"
    soup = BeautifulSoup(r.text, "html.parser")
    for t in soup(["script", "style", "nav", "footer"]):
        t.decompose()
    text = _clean(soup.get_text(" ", strip=True))[:3000]
    files = []
    for a in soup.find_all("a", href=True):
        h = a["href"]
        if re.search(r"\.(pdf|epub|docx?|zip|rar)(\?|$)", h, re.I) or "download" in h.lower():
            files.append(h if h.startswith("http") else BASE + h)
    out = f"{text}\n\nBaglanti: {url}"
    if files:
        out += "\n\nIndirme baglantilari:\n" + "\n".join(dict.fromkeys(files))
    return out


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
