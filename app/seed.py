from __future__ import annotations

from app.db import connect, init_db

COMPANIES = [
    # 电力能源
    ("国家电网", "电力能源", "https://www.sgcc.com.cn/", "https://zhaopin.sgcc.com.cn/sgcchr/static/home.html", "manual"),
    ("南方电网", "电力能源", "https://www.csg.cn/", "https://zhaopin.csg.cn/", "manual"),
    ("中国华能", "电力能源", "https://www.chng.com.cn/", "https://zhaopin.chng.com.cn/", "manual"),
    ("中国大唐", "电力能源", "https://www.china-cdt.com/", "https://www.cdtrczp.com/", "manual"),
    ("中国华电", "电力能源", "https://www.chd.com.cn/", "https://www.chd.com.cn/site/2/rczp/index.html", "manual"),
    ("国家电投", "电力能源", "https://www.spic.com.cn/", "https://zhaopin.spic.com.cn/", "manual"),
    ("三峡集团", "电力能源", "https://www.ctg.com.cn/", "https://chrcmp.chinahr.com/views/sanxia/jobs.html", "manual"),
    ("国家能源集团", "电力能源", "https://www.ceic.com/", "https://zhaopin.chnenergy.com.cn/", "manual"),
    ("中国广核", "电力能源", "https://www.cgnpc.com.cn/", "https://cgn.hotjob.cn/", "manual"),
    ("中核集团", "电力能源", "https://www.cnnc.com.cn/", "https://cnnc.zhiye.com/", "manual"),
    ("中国安能", "电力能源", "https://www.china-an.cn/", "", "manual"),
    # 通信与科技
    ("中国移动", "通信科技", "https://www.10086.cn/", "https://job.10086.cn/", "manual"),
    ("中国电信", "通信科技", "https://www.chinatelecom.com.cn/", "https://www.chinatelecom.com.cn/jobs/", "manual"),
    ("中国联通", "通信科技", "https://www.chinaunicom.com.cn/", "https://zglt2026.zhaopin.com/", "manual"),
    ("中国卫星网络集团", "通信科技", "https://www.chinasatnet.com/", "", "manual"),
    ("中国电子", "通信科技", "https://www.cec.com.cn/", "https://cec.zhiye.com/", "manual"),
    ("中国电科", "通信科技", "https://www.cetc.com.cn/", "https://cetc.zhiye.com/", "manual"),
    ("中国信科", "通信科技", "https://www.cict.com/", "", "manual"),
    ("中国星网", "通信科技", "https://www.chinasatnet.com/", "", "manual"),
    # 银行金融
    ("国家开发银行", "银行金融", "https://www.cdb.com.cn/", "https://job.cdb.com.cn/", "manual"),
    ("中国进出口银行", "银行金融", "http://www.eximbank.gov.cn/", "http://zhaopin.eximbank.gov.cn/", "manual"),
    ("中国农业发展银行", "银行金融", "http://www.adbc.com.cn/", "https://adbc.zhaopin.com/", "manual"),
    ("工商银行", "银行金融", "https://www.icbc.com.cn/", "https://job.icbc.com.cn/", "manual"),
    ("农业银行", "银行金融", "https://www.abchina.com/", "https://career.abchina.com.cn/", "manual"),
    ("中国银行", "银行金融", "https://www.boc.cn/", "https://campus.chinahr.com/pages/2026-boc", "manual"),
    ("建设银行", "银行金融", "https://www.ccb.com/", "https://job.ccb.com/", "manual"),
    ("交通银行", "银行金融", "https://www.bankcomm.com/", "https://job.bankcomm.com/", "manual"),
    ("邮储银行", "银行金融", "https://www.psbc.com/", "https://psbc2026.zhaopin.com/", "manual"),
    ("中信集团", "银行金融", "https://www.group.citic/", "https://citic.zhiye.com/", "manual"),
    ("光大集团", "银行金融", "https://www.ebchina.com/", "https://cebbank.51job.com/", "manual"),
    ("中国人保", "银行金融", "https://www.picc.com/", "https://picc.zhiye.com/", "manual"),
    ("中国人寿", "银行金融", "https://www.chinalife.com.cn/", "https://chinalife.zhiye.com/", "manual"),
    ("中国太平", "银行金融", "https://www.cntaiping.com/", "https://cntaiping.zhiye.com/", "manual"),
    ("中国出口信用保险公司", "银行金融", "https://www.sinosure.com.cn/", "", "manual"),
    # 烟草邮政铁路
    ("中国烟草总公司", "烟草邮政铁路", "http://www.tobacco.gov.cn/", "http://www.tobacco.gov.cn/gjyc/zpxx/list.shtml", "manual"),
    ("中国邮政集团", "烟草邮政铁路", "https://www.chinapost.com.cn/", "https://chinapost2026.zhaopin.com/", "manual"),
    ("中国国家铁路集团", "烟草邮政铁路", "https://www.china-railway.com.cn/", "https://rczp.china-railway.com.cn/", "manual"),
    # 石油化工
    ("中国石油", "石油化工", "https://www.cnpc.com.cn/", "https://zhaopin.cnpc.com.cn/", "manual"),
    ("中国石化", "石油化工", "http://www.sinopecgroup.com/", "http://job.sinopec.com/", "manual"),
    ("中国海油", "石油化工", "https://www.cnooc.com.cn/", "https://cnooc.zhiye.com/", "manual"),
    ("国家管网集团", "石油化工", "https://www.pipechina.com.cn/", "https://pipechina.hotjob.cn/", "manual"),
    ("中国中化", "石油化工", "https://www.sinochem.com/", "https://sinochem.zhiye.com/", "manual"),
    ("中国化学工程", "石油化工", "https://www.cncec.com.cn/", "https://cncec.zhiye.com/", "manual"),
    # 建筑交通
    ("中国建筑", "建筑交通", "https://www.cscec.com/", "https://cscec.zhiye.com/", "manual"),
    ("中国中铁", "建筑交通", "https://www.crec.cn/", "https://crec.zhiye.com/", "manual"),
    ("中国铁建", "建筑交通", "https://www.crcc.cn/", "https://crcc.zhiye.com/", "manual"),
    ("中国交建", "建筑交通", "https://www.ccccltd.cn/", "https://cccc.zhiye.com/", "manual"),
    ("中国中车", "建筑交通", "https://www.crrcgc.cc/", "https://www.crrcgc.cc/g6571.aspx", "manual"),
    ("招商局集团", "建筑交通", "https://www.cmhk.com/", "https://cmhk.zhiye.com/", "manual"),
    ("中国远洋海运", "建筑交通", "https://www.coscoshipping.com/", "https://coscoshipping.zhiye.com/", "manual"),
    ("中国物流集团", "建筑交通", "https://www.chinalogisticsgroup.com.cn/", "", "manual"),
    # 航空航天与军工装备
    ("中国航天科技", "航空航天军工", "https://www.spacechina.com/", "https://www.spacetalent.com.cn/", "manual"),
    ("中国航天科工", "航空航天军工", "https://www.casic.com.cn/", "https://casic.zhiye.com/", "manual"),
    ("中国航空工业集团", "航空航天军工", "https://www.avic.com/", "https://avic.zhiye.com/", "manual"),
    ("中国商飞", "航空航天军工", "https://www.comac.cc/", "https://comac.zhiye.com/", "manual"),
    ("中国船舶集团", "航空航天军工", "https://www.cssc.net.cn/", "https://cssc.zhiye.com/", "manual"),
    ("中国兵器工业集团", "航空航天军工", "https://www.norincogroup.com.cn/", "https://norinco.zhiye.com/", "manual"),
    ("中国兵器装备集团", "航空航天军工", "https://www.csgc.com.cn/", "", "manual"),
    ("中国航发", "航空航天军工", "https://www.aecc.cn/", "https://aecc.zhiye.com/", "manual"),
    # 装备制造与材料
    ("中国一汽", "装备制造", "https://www.faw.com.cn/", "https://faw.zhiye.com/", "manual"),
    ("东风汽车", "装备制造", "https://www.dfmc.com.cn/", "https://dfmc.zhiye.com/", "manual"),
    ("中国一重", "装备制造", "https://www.cfhi.com/", "", "manual"),
    ("国机集团", "装备制造", "https://www.sinomach.com.cn/", "https://sinomach.zhiye.com/", "manual"),
    ("东方电气", "装备制造", "https://www.dongfang.com/", "https://dec.zhiye.com/", "manual"),
    ("鞍钢集团", "装备制造", "https://www.ansteel.cn/", "https://ansteel.zhiye.com/", "manual"),
    ("中国宝武", "装备制造", "https://www.baowugroup.com/", "https://baowu.zhiye.com/", "manual"),
    ("中国铝业集团", "装备制造", "https://www.chinalco.com.cn/", "https://chinalco.zhiye.com/", "manual"),
    ("中国五矿", "装备制造", "https://www.minmetals.com.cn/", "https://minmetals.zhiye.com/", "manual"),
    ("中国有色集团", "装备制造", "https://www.cnmc.com.cn/", "", "manual"),
    # 粮油医药文旅服务
    ("中粮集团", "民生服务", "https://www.cofco.com/", "https://cofco.zhiye.com/", "manual"),
    ("中国储备粮管理集团", "民生服务", "https://www.sinograin.com.cn/", "", "manual"),
    ("华润集团", "民生服务", "https://www.crc.com.cn/", "https://cr.zhiye.com/", "manual"),
    ("中国医药集团", "民生服务", "https://www.sinopharm.com/", "https://sinopharm.zhiye.com/", "manual"),
    ("中国旅游集团", "民生服务", "https://www.ctg.cn/", "https://ctg.zhiye.com/", "manual"),
    ("中国盐业集团", "民生服务", "https://www.chinasalt.com.cn/", "", "manual"),
]

SAMPLE_JOBS = [
    ("国家电网", "2026 届校园招聘信息入口示例", "https://zhaopin.sgcc.com.cn/sgcchr/static/home.html", "官网", "待核验", "2026届、应届生", "全国", "示例数据：实际招聘要求需要通过官网公告或人工确认录入。", "", "待核验", "这是系统初始化示例，确认真实公告后可编辑或删除。"),
    ("中国移动", "2026 校园招聘官网入口示例", "https://job.10086.cn/", "官网", "待核验", "2026届、2027届、应届生", "全国", "示例数据：用于验证点击统计和待确认流程。", "", "待核验", "进入人工确认中心后可替换为真实公告正文。"),
    ("中国国家铁路集团", "铁路人才招聘网入口示例", "https://rczp.china-railway.com.cn/", "官网", "待核验", "应届生、择业期", "全国", "示例数据：铁路系统岗位通常需以官方公告和各铁路局公告为准。", "", "待核验", "该记录用于演示数据源复核和人工确认流程。"),
]


def seed() -> None:
    init_db()
    with connect() as conn:
        conn.executemany(
            """
            INSERT INTO companies (name, industry, website_url, career_url, source_mode)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(name) DO UPDATE SET
                industry=excluded.industry,
                website_url=excluded.website_url,
                career_url=excluded.career_url,
                source_mode=excluded.source_mode,
                updated_at=CURRENT_TIMESTAMP
            """,
            COMPANIES,
        )
        existing = conn.execute("SELECT COUNT(*) AS count FROM recruitments").fetchone()["count"]
        if existing == 0:
            conn.executemany(
                """
                INSERT INTO recruitments (
                    company_name, title, source_url, source_type, credibility,
                    target_graduates, cities, requirements_summary, deadline, status, raw_text
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                SAMPLE_JOBS,
            )

        companies = conn.execute(
            """
            SELECT id, name, career_url, website_url
            FROM companies
            WHERE COALESCE(career_url, '') <> ''
            ORDER BY industry, name
            """
        ).fetchall()
        for company in companies:
            exists = conn.execute(
                """
                SELECT 1 FROM recruitments
                WHERE company_name = ? AND source_url = ?
                LIMIT 1
                """,
                (company["name"], company["career_url"]),
            ).fetchone()
            if exists:
                continue
            conn.execute(
                """
                INSERT INTO recruitments (
                    company_id, company_name, title, source_url, source_type, credibility,
                    target_graduates, cities, requirements_summary, deadline, status, raw_text
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    company["id"],
                    company["name"],
                    f"{company['name']}招聘官网入口待确认",
                    (company["career_url"] or company["website_url"]),
                    "招聘官网",
                    "待核验",
                    "应届生、择业期",
                    "全国/以公告为准",
                    "当前先指向公司官网或官方招聘入口，避免年度招聘专题页失效。具体岗位、招聘要求和截止日期后续通过官网公告或人工确认补充。",
                    "",
                    "待核验",
                    "系统根据公司源自动生成的官网入口记录，用于招聘大厅集中查看和后续人工确认。",
                ),
            )


if __name__ == "__main__":
    seed()
    print(f"Database initialized with {len(COMPANIES)} central SOE/state-owned company sources.")
