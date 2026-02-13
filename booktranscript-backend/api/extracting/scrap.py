import requests
from bs4 import BeautifulSoup
from typing import Tuple


@staticmethod
def _normalize_text(s: str) -> str:
            return " ".join((s or "").replace("\u00A0", " ").split())

def _extract_url_text(self, url: str) -> Tuple[str, str]:
            r = requests.get(
                url,
                headers={"user-agent": "BookAnalyzerBot/1.0"},
                timeout=20,
                allow_redirects=True,
            )
            if r.status_code >= 400:
                raise ValueError(f"Fetch failed: {r.status_code}")
            ct = r.headers.get("content-type", "")
            if "text/html" not in ct:
                raise ValueError("URL is not HTML")
            soup = BeautifulSoup(r.text, "lxml")
            title = (soup.title.string if soup.title else url).strip()
            for tag in soup(["script", "style", "noscript"]):
                tag.decompose()
            text = self._normalize_text(soup.get_text(" ", strip=True))
            if len(text) < 500:
                raise ValueError("Content too short")
            return title, text