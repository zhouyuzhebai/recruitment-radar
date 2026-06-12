from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse

import requests

SUSPICIOUS_TOKENS = ("404", "error", "notfound", "not-found", "页面不存在", "页面已经被移走", "您请求的页面不存在")


@dataclass
class LinkCheckResult:
    checked_url: str
    final_url: str
    http_status: int | None
    result: str
    reason: str


def verify_url(url: str, timeout: int = 10) -> LinkCheckResult:
    if not url or not url.strip():
        return LinkCheckResult(url, "", None, "failed", "链接为空")
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        return LinkCheckResult(url, "", None, "failed", "只支持 http/https 链接")

    headers = {"User-Agent": "Mozilla/5.0 RecruitmentRadar/0.1 link-harness"}
    try:
        response = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
    except requests.RequestException as exc:
        return LinkCheckResult(url, "", None, "failed", f"请求失败：{exc}")

    final_url = response.url
    final_lower = final_url.lower()
    text_sample = response.text[:1200].lower() if response.text else ""
    suspicious = any(token.lower() in final_lower or token.lower() in text_sample for token in SUSPICIOUS_TOKENS)

    if response.status_code >= 400:
        return LinkCheckResult(url, final_url, response.status_code, "failed", f"HTTP {response.status_code}")
    if suspicious:
        return LinkCheckResult(url, final_url, response.status_code, "warning", "疑似错误页或页面已迁移")
    if final_url.rstrip("/") != url.rstrip("/"):
        return LinkCheckResult(url, final_url, response.status_code, "warning", "发生跳转，需复核最终页面")
    return LinkCheckResult(url, final_url, response.status_code, "ok", "链接可访问")
