"""Islamport (الموسوعة الشاملة) arama araci - Claude icin MCP sunucusu."""
import os
import re
from urllib.parse import quote

import httpx
from bs4 import BeautifulSoup
from mcp.server.fastmcp import FastMCP

BASE = "http://islamport.com"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; IslamportSearchMCP/1.0; kisisel kullanim)"}

# Sitenin arama adresi kesin bilinmiyor; sirayla denenir, calisan hatirlanir.
# Kesin adresi ogrenince sadece bu listeyi guncellemek yeterli.
SEARCH_PATHS = ["/cgi-bin/l/l-bl/search.cgi", "/cgi-bin/l/search.cgi"]
PARAM_NAMES = ["q", "query", "words", "keyword", "search"]
_working = {"url_tpl": None}  # {q} yerine kodlanmis sorgu konur

mcp = FastMCP(
    "islamport-search",
    host="0.0.0.0",
    port=int(os.environ.get("PORT", 8000)),
)


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def _page(html_bytes: bytes, limit: int):
    soup = BeautifulSoup(html_bytes, "html.parser")
    for t in soup(["script", "style"]):
        t.decompose()
    text = _clean(soup.get_text(" ", strip=True))
    links, seen = [], set()
    for a in soup.find_all("a", href=True):
        h = a["href"]
        if h.startswith("#") or h.startswith("javascript"):
            continue
        url = h if h.startswith("http") else BASE + (h if h.startswith("/") else "/" + h)
        if url in seen:
            continue
        seen.add(url)
        label = _clean(a.get_text(" ", strip=True))
        if label:
            links.append(f"{label} -> {url}")
        if len(links) >= limit:
            break
    return text, links


def _enc(q: str, enc: str) -> str:
    return quote(q.encode(enc, errors="ignore"))


@mcp.tool()
async def search_islamport(query: str, limit: int = 10) -> str:
    """islamport.com (الموسوعة الشاملة) sitesinde Arapca arama yapar. Sonuc sayfasinin
    metnini ve baglantilarini dondurur (ornek sorgu: 'إنما الأعمال بالنيات', 'تفسير سورة الفاتحة').
    limit: dondurulecek baglanti sayisi (1-30)."""
    limit = max(1, min(limit, 30))
    tried = []
    async with httpx.AsyncClient(headers=HEADERS, timeout=20, follow_redirects=True) as client:
        templates = []
        if _working["url_tpl"]:
            templates.append(_working["url_tpl"])
        for path in SEARCH_PATHS:
            for p in PARAM_NAMES:
                for enc in ("utf-8", "cp1256"):
                    templates.append((f"{BASE}{path}?{p}=" + "{q}", enc))
        for tpl, enc in [t if isinstance(t, tuple) else (t, "utf-8") for t in templates]:
            url = tpl.replace("{q}", _enc(query, enc))
            try:
                r = await client.get(url)
            except httpx.HTTPError:
                tried.append(url)
                continue
            tried.append(url)
            if r.status_code != 200:
                continue
            text, links = _page(r.content, limit)
            if len(text) > 500 and query.split()[0] in text:
                _working["url_tpl"] = (tpl, enc)
                return f"Kaynak: {url}\n\n{text[:5000]}\n\nBaglantilar:\n" + "\n".join(links)
    return (
        "Sitenin arama adresi taninmadi veya sonuc yok. Denenen adreslerden bazilari:\n"
        + "\n".join(tried[:6])
        + f"\n\nSiteyi dogrudan acin: {BASE}"
    )


@mcp.tool()
async def get_page(url: str) -> str:
    """Bir islamport.com sayfasini (kitap, bolum, sonuc) acip metnini getirir.
    url: islamport.com adresi."""
    if not re.match(r"^https?://(www\.)?islamport\.com/", url):
        return "Yalnizca islamport.com adresleri desteklenir."
    async with httpx.AsyncClient(headers=HEADERS, timeout=25, follow_redirects=True) as client:
        r = await client.get(url)
    if r.status_code != 200:
        return f"Sayfa acilamadi (HTTP {r.status_code}): {url}"
    text, links = _page(r.content, 20)
    return f"{text[:6000]}\n\nBaglantilar:\n" + "\n".join(links)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
