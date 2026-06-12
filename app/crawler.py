from __future__ import annotations

import requests
from bs4 import BeautifulSoup


def fetch_public_page(url: str) -> dict:
    headers = {
        "User-Agent": "Mozilla/5.0 RecruitmentRadar/0.1 (+local personal research)"
    }
    response = requests.get(url, headers=headers, timeout=15)
    response.raise_for_status()
    response.encoding = response.apparent_encoding or response.encoding
    soup = BeautifulSoup(response.text, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    text = soup.get_text("\n", strip=True)
    return {"title": title, "text": text[:5000], "url": response.url}
