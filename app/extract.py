from __future__ import annotations

import re


def extract_deadline(text: str) -> str:
    patterns = [
        r"(?:截止|报名截止|网申截止|投递截止)[^\d]{0,8}(\d{4}[./年-]\d{1,2}[./月-]\d{1,2}日?)",
        r"(\d{4}[./年-]\d{1,2}[./月-]\d{1,2}日?)[^\n]{0,12}(?:截止|前)",
        r"(?:截止|报名截止|网申截止|投递截止)[^\d]{0,8}(\d{1,2}[./月-]\d{1,2}日?)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return normalize_date(match.group(1))
    return ""


def extract_graduates(text: str) -> str:
    years = sorted(set(re.findall(r"20(?:25|26|27)届", text)))
    labels = []
    if "应届" in text:
        labels.append("应届生")
    if "择业期" in text:
        labels.append("择业期")
    return "、".join(years + labels)


def extract_summary(text: str, limit: int = 180) -> str:
    cleaned = re.sub(r"\s+", " ", text).strip()
    keywords = ["招聘对象", "任职要求", "岗位要求", "专业要求", "学历要求", "报名条件"]
    for keyword in keywords:
        index = cleaned.find(keyword)
        if index >= 0:
            return cleaned[index : index + limit]
    return cleaned[:limit]


def normalize_date(value: str) -> str:
    value = value.strip()
    value = value.replace("年", "-").replace("月", "-").replace("日", "")
    value = value.replace(".", "-").replace("/", "-")
    return re.sub(r"-+", "-", value).strip("-")
