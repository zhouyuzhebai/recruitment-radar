from __future__ import annotations

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.crawler import fetch_public_page
from app.db import BASE_DIR, connect, init_db, row, rows
from app.extract import extract_deadline, extract_graduates, extract_summary
from app.harness import LinkCheckResult, verify_url

app = FastAPI(title="央国企应届生招聘信息聚合工具")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


def save_link_check(result: LinkCheckResult, company_id: int | None = None, recruitment_id: int | None = None) -> None:
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO link_checks (company_id, recruitment_id, checked_url, final_url, http_status, result, reason)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (company_id, recruitment_id, result.checked_url, result.final_url, result.http_status, result.result, result.reason),
        )


@app.on_event("startup")
def startup() -> None:
    init_db()




@app.get("/flow", response_class=HTMLResponse)
def flow(request: Request):
    modules = [
        {
            "order": "01",
            "name": "数据源管理",
            "status": "已搭框架",
            "goal": "维护央国企公司池、官网、招聘入口、行业分类和链接状态。",
            "inputs": "公司名称、行业、官网 URL、招聘入口、采集方式、备注。",
            "outputs": "可被采集器和人工确认中心使用的标准公司源。",
            "next_steps": "继续补全缺失招聘入口；按电力、银行、运营商等重点行业优先复核。",
            "href": "/sources",
        },
        {
            "order": "02",
            "name": "链接复核 Harness",
            "status": "已接入",
            "goal": "防止招聘链接跳到 404、错误页、迁移页或无效页面。",
            "inputs": "官网招聘入口或招聘公告链接。",
            "outputs": "ok、warning、failed 复核结果，以及最终跳转地址和原因。",
            "next_steps": "把 warning/failed 的公司放入人工确认队列，替换为最新地址。",
            "href": "/sources",
        },
        {
            "order": "03",
            "name": "招聘信息采集",
            "status": "基础版",
            "goal": "每天从官网、公告页和补充来源发现校招/应届生招聘信息。",
            "inputs": "公司源、招聘入口、页面文本、搜索或转载线索。",
            "outputs": "待核验或开放中的招聘记录。",
            "next_steps": "为国家电网、运营商、银行、烟草、铁路等高价值源写专用解析器。",
            "href": "/sources",
        },
        {
            "order": "04",
            "name": "人工确认中心",
            "status": "已搭框架",
            "goal": "处理官网抓不到、转载线索、登录限制和你手动发现的招聘公告。",
            "inputs": "公告全文、来源链接、截图/PDF 后续扩展、手动字段。",
            "outputs": "官方确认、平台确认、转载线索或待核验的招聘信息。",
            "next_steps": "增加编辑已有记录、批量确认、截图/PDF OCR。",
            "href": "/manual",
        },
        {
            "order": "05",
            "name": "招聘大厅",
            "status": "已搭框架",
            "goal": "给应届生查看当前开放招聘、要求摘要、截止日期和官网投递入口。",
            "inputs": "已确认招聘记录、待核验记录、点击统计、链接复核状态。",
            "outputs": "可搜索、可筛选、可点击追踪热度的招聘列表。",
            "next_steps": "增加届别、城市、专业、即将截止、新增岗位等筛选标签。",
            "href": "/",
        },
        {
            "order": "06",
            "name": "统计看板",
            "status": "已搭框架",
            "goal": "观察开了多少家公司、哪些行业多、哪些岗位热门、哪些待确认。",
            "inputs": "招聘记录、点击记录、公司行业、抓取日志。",
            "outputs": "公司数、岗位数、点击榜、行业分布、抓取失败概览。",
            "next_steps": "补每日新增趋势、即将截止趋势、热门公司排行。",
            "href": "/stats",
        },
        {
            "order": "07",
            "name": "微信提醒",
            "status": "待开发",
            "goal": "新增招聘、即将截止、收藏岗位、抓取失败时主动提醒。",
            "inputs": "招聘变更、截止日期、收藏列表、失败日志。",
            "outputs": "企业微信群机器人或 Server 酱推送消息。",
            "next_steps": "先选提醒渠道，再做配置页和发送日志。",
            "href": "#",
        },
        {
            "order": "08",
            "name": "部署与备份",
            "status": "待后置",
            "goal": "本地稳定后再 Docker 化，最终支持公网部署和数据备份。",
            "inputs": "应用代码、SQLite 数据、环境变量、定时任务。",
            "outputs": "可迁移、可备份、可部署的运行环境。",
            "next_steps": "功能稳定后补 Dockerfile、docker-compose、数据库备份脚本。",
            "href": "#",
        },
    ]
    return templates.TemplateResponse("flow.html", {"request": request, "modules": modules})


@app.get("/", response_class=HTMLResponse)
def home(request: Request, industry: str = "", status: str = "", q: str = "", link_status: str = "ok"):
    industries = rows(
        """
        SELECT c.industry,
               COUNT(DISTINCT c.id) AS company_count,
               COUNT(r.id) AS job_count,
               SUM(CASE WHEN r.status='开放中' THEN 1 ELSE 0 END) AS open_count,
               SUM(CASE WHEN r.status='待核验' THEN 1 ELSE 0 END) AS pending_count
        FROM companies c
        LEFT JOIN recruitments r ON r.company_id = c.id OR r.company_name = c.name
        GROUP BY c.industry
        ORDER BY c.industry
        """
    )
    has_filter = bool(industry or status or q)
    jobs = []
    if has_filter:
        conditions = []
        params = []
        if industry:
            conditions.append("COALESCE(c.industry, '') = ?")
            params.append(industry)
        if status:
            conditions.append("r.status = ?")
            params.append(status)
        if q:
            conditions.append("(r.company_name LIKE ? OR r.title LIKE ? OR r.requirements_summary LIKE ?)")
            params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])
        if link_status == "ok":
            conditions.append("(lc.result = 'ok' OR lc.result IS NULL)")
        elif link_status == "review":
            conditions.append("lc.result IN ('warning', 'failed')")
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        jobs = rows(
            f"""
            SELECT r.*, c.industry,
                   c.website_url AS company_website_url,
                   c.career_url AS company_career_url,
                   lc.result AS last_link_result,
                   lc.reason AS last_link_reason,
                   lc.final_url AS last_final_url
            FROM recruitments r
            LEFT JOIN companies c ON c.id = r.company_id OR c.name = r.company_name
            LEFT JOIN link_checks lc ON lc.id = (
                SELECT id FROM link_checks
                WHERE recruitment_id = r.id
                ORDER BY created_at DESC
                LIMIT 1
            )
            {where}
            ORDER BY
                CASE r.status WHEN '开放中' THEN 0 WHEN '待核验' THEN 1 ELSE 2 END,
                r.created_at DESC
            """,
            tuple(params),
        )
    hall_summary = {
        "total": row("SELECT COUNT(*) AS value FROM recruitments")["value"],
        "open": row("SELECT COUNT(*) AS value FROM recruitments WHERE status='开放中'")["value"],
        "pending": row("SELECT COUNT(*) AS value FROM recruitments WHERE status='待核验'")["value"],
        "companies": row("SELECT COUNT(DISTINCT company_name) AS value FROM recruitments")["value"],
        "clicks": row("SELECT COALESCE(SUM(clicks), 0) AS value FROM recruitments")["value"],
    }
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "jobs": jobs,
            "industries": industries,
            "filters": {"industry": industry, "status": status, "q": q, "link_status": link_status},
            "hall_summary": hall_summary,
            "has_filter": has_filter,
        },
    )


@app.get("/stats", response_class=HTMLResponse)
def stats(request: Request):
    summary = {
        "companies": row("SELECT COUNT(*) AS value FROM companies")["value"],
        "jobs": row("SELECT COUNT(*) AS value FROM recruitments")["value"],
        "open_jobs": row("SELECT COUNT(*) AS value FROM recruitments WHERE status='开放中'")["value"],
        "pending_jobs": row("SELECT COUNT(*) AS value FROM recruitments WHERE status='待核验'")["value"],
        "clicks": row("SELECT COALESCE(SUM(clicks), 0) AS value FROM recruitments")["value"],
    }
    industries = rows(
        """
        SELECT c.industry, COUNT(r.id) AS job_count
        FROM companies c
        LEFT JOIN recruitments r ON r.company_id = c.id OR r.company_name = c.name
        GROUP BY c.industry
        ORDER BY job_count DESC, c.industry
        """
    )
    hot_jobs = rows(
        """
        SELECT company_name, title, clicks, status
        FROM recruitments
        ORDER BY clicks DESC, created_at DESC
        LIMIT 10
        """
    )
    recent_logs = rows(
        """
        SELECT l.*, c.name AS company_name
        FROM crawl_logs l
        LEFT JOIN companies c ON c.id = l.company_id
        ORDER BY l.created_at DESC
        LIMIT 12
        """
    )
    return templates.TemplateResponse(
        "stats.html",
        {
            "request": request,
            "summary": summary,
            "industries": industries,
            "hot_jobs": hot_jobs,
            "recent_logs": recent_logs,
        },
    )




@app.get("/daily", response_class=HTMLResponse)
def daily(request: Request):
    latest_checks = rows(
        """
        SELECT lc.*, c.name AS company_name, c.industry
        FROM link_checks lc
        LEFT JOIN companies c ON c.id = lc.company_id
        WHERE lc.id IN (
            SELECT MAX(id) FROM link_checks
            WHERE company_id IS NOT NULL AND recruitment_id IS NULL
            GROUP BY company_id
        )
        ORDER BY lc.created_at DESC
        """
    )
    summary = {
        "checked": len(latest_checks),
        "ok": sum(1 for item in latest_checks if item["result"] == "ok"),
        "warning": sum(1 for item in latest_checks if item["result"] == "warning"),
        "failed": sum(1 for item in latest_checks if item["result"] == "failed"),
        "pending_jobs": row("SELECT COUNT(*) AS value FROM recruitments WHERE status='待核验'")["value"],
        "open_jobs": row("SELECT COUNT(*) AS value FROM recruitments WHERE status='开放中'")["value"],
    }
    action_items = [item for item in latest_checks if item["result"] in {"warning", "failed"}][:20]
    return templates.TemplateResponse(
        "daily.html",
        {
            "request": request,
            "summary": summary,
            "latest_checks": latest_checks[:30],
            "action_items": action_items,
        },
    )


@app.get("/manual", response_class=HTMLResponse)
def manual(request: Request):
    companies = rows("SELECT id, name, industry FROM companies ORDER BY industry, name")
    pending = rows(
        """
        SELECT *
        FROM recruitments
        WHERE status='待核验'
        ORDER BY created_at DESC
        LIMIT 20
        """
    )
    return templates.TemplateResponse(
        "manual.html",
        {"request": request, "companies": companies, "pending": pending, "preview": None},
    )


@app.post("/manual/preview", response_class=HTMLResponse)
def manual_preview(request: Request, raw_text: str = Form(""), source_url: str = Form("")):
    companies = rows("SELECT id, name, industry FROM companies ORDER BY industry, name")
    preview = {
        "title": raw_text.splitlines()[0][:80] if raw_text.strip() else "",
        "target_graduates": extract_graduates(raw_text),
        "deadline": extract_deadline(raw_text),
        "requirements_summary": extract_summary(raw_text),
        "raw_text": raw_text,
        "source_url": source_url,
    }
    pending = rows("SELECT * FROM recruitments WHERE status='待核验' ORDER BY created_at DESC LIMIT 20")
    return templates.TemplateResponse(
        "manual.html",
        {"request": request, "companies": companies, "pending": pending, "preview": preview},
    )


@app.post("/manual/create")
def manual_create(
    company_id: int = Form(0),
    company_name: str = Form(""),
    title: str = Form(...),
    source_url: str = Form(""),
    source_type: str = Form("官网"),
    credibility: str = Form("官方确认"),
    target_graduates: str = Form(""),
    cities: str = Form(""),
    majors: str = Form(""),
    requirements_summary: str = Form(""),
    deadline: str = Form(""),
    status: str = Form("开放中"),
    raw_text: str = Form(""),
):
    selected = row("SELECT * FROM companies WHERE id=?", (company_id,)) if company_id else None
    final_company = selected["name"] if selected else company_name.strip()
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO recruitments (
                company_id, company_name, title, source_url, source_type, credibility,
                target_graduates, cities, majors, requirements_summary, deadline, status, raw_text
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                company_id or None,
                final_company,
                title,
                source_url,
                source_type,
                credibility,
                target_graduates,
                cities,
                majors,
                requirements_summary,
                deadline,
                status,
                raw_text,
            ),
        )
    return RedirectResponse("/", status_code=303)


@app.post("/jobs/{job_id}/status")
def update_job_status(job_id: int, status: str = Form(...), credibility: str = Form("官方确认")):
    with connect() as conn:
        conn.execute(
            "UPDATE recruitments SET status=?, credibility=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (status, credibility, job_id),
        )
    return RedirectResponse("/manual", status_code=303)


@app.get("/sources", response_class=HTMLResponse)
def sources(request: Request):
    companies = rows(
        """
        SELECT c.*,
               lc.result AS last_check_result,
               lc.reason AS last_check_reason,
               lc.http_status AS last_http_status,
               lc.final_url AS last_final_url,
               lc.created_at AS last_checked_at
        FROM companies c
        LEFT JOIN link_checks lc ON lc.id = (
            SELECT id FROM link_checks
            WHERE company_id = c.id AND recruitment_id IS NULL
            ORDER BY created_at DESC
            LIMIT 1
        )
        ORDER BY c.industry, c.name
        """
    )
    summary = {
        "sources": row("SELECT COUNT(*) AS value FROM companies")["value"],
        "enabled": row("SELECT COUNT(*) AS value FROM companies WHERE enabled=1")["value"],
        "with_url": row("SELECT COUNT(*) AS value FROM companies WHERE COALESCE(career_url, '') <> ''")["value"],
        "without_url": row("SELECT COUNT(*) AS value FROM companies WHERE COALESCE(career_url, '') = ''")["value"],
        "open_companies": row("SELECT COUNT(DISTINCT company_name) AS value FROM recruitments WHERE status='开放中'")["value"],
        "pending_jobs": row("SELECT COUNT(*) AS value FROM recruitments WHERE status='待核验'")["value"],
        "link_warnings": row("SELECT COUNT(*) AS value FROM link_checks WHERE result IN ('warning', 'failed')")["value"],
    }
    industry_counts = rows(
        """
        SELECT industry, COUNT(*) AS count
        FROM companies
        GROUP BY industry
        ORDER BY count DESC, industry
        """
    )
    status_counts = rows(
        """
        SELECT status, COUNT(*) AS count
        FROM recruitments
        GROUP BY status
        ORDER BY count DESC, status
        """
    )
    recent_checks = rows(
        """
        SELECT lc.*, c.name AS company_name
        FROM link_checks lc
        LEFT JOIN companies c ON c.id = lc.company_id
        ORDER BY lc.created_at DESC
        LIMIT 12
        """
    )
    return templates.TemplateResponse(
        "sources.html",
        {
            "request": request,
            "companies": companies,
            "summary": summary,
            "industry_counts": industry_counts,
            "status_counts": status_counts,
            "recent_checks": recent_checks,
        },
    )


@app.post("/sources/create")
def create_source(
    name: str = Form(...),
    industry: str = Form(...),
    website_url: str = Form(""),
    career_url: str = Form(""),
    source_mode: str = Form("manual"),
    notes: str = Form(""),
):
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO companies (name, industry, website_url, career_url, source_mode, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(name) DO UPDATE SET
                industry=excluded.industry,
                website_url=excluded.website_url,
                career_url=excluded.career_url,
                source_mode=excluded.source_mode,
                notes=excluded.notes,
                updated_at=CURRENT_TIMESTAMP
            """,
            (name, industry, website_url, career_url, source_mode, notes),
        )
    return RedirectResponse("/sources", status_code=303)


@app.post("/crawl/company/{company_id}")
def crawl_company(company_id: int):
    company = row("SELECT * FROM companies WHERE id=?", (company_id,))
    if not company:
        return RedirectResponse("/sources", status_code=303)
    target_url = company["career_url"] or company["website_url"]
    try:
        page = fetch_public_page(target_url)
        with connect() as conn:
            conn.execute(
                """
                INSERT INTO crawl_logs (company_id, status, message, discovered_title, discovered_url)
                VALUES (?, ?, ?, ?, ?)
                """,
                (company_id, "success", "基础页面抓取成功，等待人工确认或专用解析器处理。", page["title"], page["url"]),
            )
            conn.execute(
                """
                INSERT INTO recruitments (
                    company_id, company_name, title, source_url, source_type, credibility,
                    target_graduates, requirements_summary, deadline, status, raw_text
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    company_id,
                    company["name"],
                    page["title"] or f"{company['name']}招聘入口抓取结果",
                    page["url"],
                    "官网",
                    "待核验",
                    extract_graduates(page["text"]),
                    extract_summary(page["text"]),
                    extract_deadline(page["text"]),
                    "待核验",
                    page["text"],
                ),
            )
    except Exception as exc:
        with connect() as conn:
            conn.execute(
                "INSERT INTO crawl_logs (company_id, status, message, discovered_url) VALUES (?, ?, ?, ?)",
                (company_id, "failed", str(exc), target_url),
            )
    return RedirectResponse("/sources", status_code=303)


@app.post("/verify/company/{company_id}")
def verify_company(company_id: int):
    company = row("SELECT * FROM companies WHERE id=?", (company_id,))
    if company:
        target_url = company["career_url"] or company["website_url"]
        result = verify_url(target_url)
        save_link_check(result, company_id=company_id)
    return RedirectResponse("/sources", status_code=303)


@app.post("/verify/sources")
def verify_sources(limit: int = Form(20)):
    companies = rows(
        """
        SELECT * FROM companies
        WHERE enabled=1 AND COALESCE(career_url, website_url, '') <> ''
        ORDER BY updated_at DESC, id DESC
        LIMIT ?
        """,
        (limit,),
    )
    for company in companies:
        target_url = company["career_url"] or company["website_url"]
        save_link_check(verify_url(target_url), company_id=company["id"])
    return RedirectResponse("/sources", status_code=303)


@app.get("/go/{job_id}", response_class=HTMLResponse)
def go(job_id: int, request: Request, force: int = 0):
    job = row("SELECT * FROM recruitments WHERE id=?", (job_id,))
    if not job or not job["source_url"]:
        return RedirectResponse("/")
    with connect() as conn:
        conn.execute("UPDATE recruitments SET clicks=clicks+1 WHERE id=?", (job_id,))
        conn.execute(
            "INSERT INTO click_events (recruitment_id, user_agent) VALUES (?, ?)",
            (job_id, request.headers.get("user-agent", "")),
        )
    if force:
        return RedirectResponse(job["source_url"])
    result = verify_url(job["source_url"], timeout=8)
    save_link_check(result, company_id=job["company_id"], recruitment_id=job_id)
    if result.result != "ok":
        return templates.TemplateResponse(
            "link_warning.html",
            {"request": request, "job": job, "check": result},
            status_code=200,
        )
    return RedirectResponse(job["source_url"])
