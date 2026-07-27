#!/usr/bin/env python3
"""碳化矽（SiC）論文／專利週檢索腳本。

可重複執行，預設抓「今天往前 7 天」的論文與專利，輸出 Markdown 片段。

用法:
    python3 scripts/sic_search.py                 # 近 7 天
    python3 scripts/sic_search.py --days 30       # 近 30 天
    python3 scripts/sic_search.py --start 2026-07-20 --end 2026-07-27

資料來源:
    - Crossref REST API        論文（等價於 Google Scholar 層，涵蓋 IEEE/Elsevier/Springer/MDPI/ACS/IOP/Nature）
    - WIPO PATENTSCOPE         專利（可用公開日 DP:[dd.mm.yyyy TO dd.mm.yyyy] 精確過濾）
    - FreePatentsOnline        美國核准案 ISD / 公開案 PD
    - J-STAGE Search API       日文文獻
    - Google Patents XHR       中文／全球（注意：全文索引有數週延遲）

註: 本沙箱對外 HTTP 受限，實際執行需在可連外環境。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import ssl
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (compatible; SiCWeeklyBot/1.0)"
TIMEOUT = 30

KEYWORDS_EN = [
    "silicon carbide", "SiC MOSFET", "SiC power device", "solid state transformer",
    "HVDC", "800V", "1200V", "SiC waveguide", "electric vehicle SiC",
]
KEYWORDS_ZH = ["碳化矽", "碳化硅", "功率元件", "固態變壓器", "資料中心", "電動車"]
KEYWORDS_JA = ["炭化ケイ素", "SiC", "パワー半導体"]
COMPANIES = [
    "Wolfspeed", "Infineon", "ROHM", "onsemi", "ON Semiconductor",
    "Coherent", "Navitas", "晶盛機電", "昇陽半導體",
]

_CTX = ssl.create_default_context()
_CTX.check_hostname = False
_CTX.verify_mode = ssl.CERT_NONE


def get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=TIMEOUT, context=_CTX) as r:
        return r.read().decode("utf-8", "replace")


def crossref(query: str, start: dt.date, end: dt.date, rows: int = 20) -> list[dict]:
    """以 Crossref 檢索指定期間建檔／出版之論文。"""
    params = {
        "query.bibliographic": query,
        "filter": f"from-created-date:{start},until-created-date:{end}",
        "rows": str(rows),
        "select": "title,DOI,URL,container-title,published,created",
    }
    url = "https://api.crossref.org/works?" + urllib.parse.urlencode(params)
    data = json.loads(get(url))
    out = []
    for it in data["message"]["items"]:
        out.append({
            "title": (it.get("title") or ["(no title)"])[0],
            "journal": (it.get("container-title") or [""])[0],
            "doi": it.get("DOI", ""),
            "url": it.get("URL", ""),
            "date": "-".join(str(x) for x in
                             it.get("published", it.get("created", {})).get("date-parts", [[""]])[0]),
        })
    return out


def patentscope_url(field: str, term: str, start: dt.date, end: dt.date) -> str:
    """組出 WIPO PATENTSCOPE 依公開日過濾之檢索網址（供人工／瀏覽器抓取）。"""
    q = f'{field}:("{term}") AND DP:[{start:%d.%m.%Y} TO {end:%d.%m.%Y}]'
    return ("https://patentscope.wipo.int/search/en/result.jsf?query="
            + urllib.parse.quote(q) + "&sortOption=Pub+Date+Desc")


def fpo_url(expr: str, granted: bool = True) -> str:
    """組出 FreePatentsOnline 專家檢索網址。"""
    params = {
        "p": "1", "srch": "xprtsrch", "query_txt": expr,
        "uspat": "on" if granted else "off",
        "usapp": "off" if granted else "on",
        "depat": "off", "jp": "off",
        "date_range": "all", "stemming": "on", "sort": "chron",
    }
    return "https://www.freepatentsonline.com/result.html?" + urllib.parse.urlencode(params)


def jstage(term: str, year: int, count: int = 30) -> str:
    params = {"service": "3", "text": term, "pubyearfrom": str(year), "count": str(count)}
    return "https://api.jstage.jst.go.jp/searchapi/do?" + urllib.parse.urlencode(params)


def gpatents_url(term: str, start: dt.date, end: dt.date) -> str:
    q = chr(34)
    inner = (f"q={q}{term}{q}"
             f"&after=publication:{start:%Y%m%d}&before=publication:{end:%Y%m%d}")
    return "https://patents.google.com/xhr/query?url=" + urllib.parse.quote(inner, safe="")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--start")
    ap.add_argument("--end")
    a = ap.parse_args()

    end = dt.date.fromisoformat(a.end) if a.end else dt.date.today()
    start = dt.date.fromisoformat(a.start) if a.start else end - dt.timedelta(days=a.days)

    print(f"# SiC 檢索 {start} ~ {end}\n")

    print("## 論文（Crossref）\n")
    seen: set[str] = set()
    for kw in KEYWORDS_EN:
        try:
            items = crossref(kw, start, end, rows=15)
        except Exception as e:  # noqa: BLE001
            print(f"- [{kw}] 取得失敗：{type(e).__name__}（此環境可能無對外網路）")
            continue
        for it in items:
            low = it["title"].lower()
            if not any(t in low for t in ("sic", "silicon carbide", "carbide")):
                continue
            if it["doi"] in seen:
                continue
            seen.add(it["doi"])
            print(f"- **{it['title']}**")
            print(f"  - {it['journal']}｜{it['date']}")
            print(f"  - {it['url']}")

    print("\n## 專利檢索入口（依公開日精確過濾）\n")
    for term in ("silicon carbide", "SiC"):
        print(f"- WIPO PATENTSCOPE 標題「{term}」：{patentscope_url('EN_TI', term, start, end)}")
    print(f"- WIPO PATENTSCOPE 全文「silicon carbide」："
          f"{patentscope_url('EN_ALLTXT', 'silicon carbide', start, end)}")
    q = chr(34)
    grant_expr = f"TTL/{q}silicon carbide{q} AND ISD/{start:%-m/%-d/%Y}->{end:%-m/%-d/%Y}"
    pub_expr = f"TTL/{q}carbide{q} AND PD/{end:%-m/%-d/%Y}"
    print(f"- FPO 美國核准（標題含 silicon carbide）：{fpo_url(grant_expr, True)}")
    print(f"- FPO 美國公開（標題含 carbide）：{fpo_url(pub_expr, False)}")
    print(f"- Google Patents（注意索引延遲）：{gpatents_url('silicon carbide', start, end)}")
    print(f"- J-STAGE（日文）：{jstage('炭化ケイ素', end.year)}")
    print("- TIPO GPSS（需人工，Cloudflare 驗證）：https://tiponet.tipo.gov.tw/gpss2/gpsskmc/gpssbkm")

    print("\n## 廠商追蹤\n")
    for c in COMPANIES:
        print(f"- {c}: https://patents.google.com/?assignee={urllib.parse.quote(c)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
