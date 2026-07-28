#!/usr/bin/env python3
"""SiC 論文／專利週檢索腳本。

可重複執行，預設抓「今天往前 7 天」的論文與專利。
自動將輸出寫入 reports/{YYYY-MM-DD}/ 日期資料夾。

用法:
    python3 scripts/sic_search.py                     # 近 7 天，輸出至 reports/{今天}/
    python3 scripts/sic_search.py --days 30           # 近 30 天
    python3 scripts/sic_search.py --start YYYY-MM-DD --end YYYY-MM-DD
    python3 scripts/sic_search.py --stdout            # 僅輸出至 stdout，不寫檔

資料來源:
    - Crossref REST API        論文（等價於 Google Scholar 層）
    - WIPO PATENTSCOPE         專利（可用公開日 DP:[dd.mm.yyyy TO dd.mm.yyyy] 精確過濾）
    - FreePatentsOnline        美國核准案 ISD / 公開案 PD
    - J-STAGE Search API       日文文獻
    - Google Patents XHR       中文／全球（注意：全文索引有數週延遲）

輸出:
    reports/{YYYY-MM-DD}/{YYYY-MM-DD}-SiC-檢索結果.md
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import ssl
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (compatible; SiCWeeklyBot/1.0)"
TIMEOUT = 30

# ── 檢索關鍵字 ──────────────────────────────────────────────
KEYWORDS_EN = [
    "silicon carbide", "SiC MOSFET", "SiC power device", "solid state transformer",
    "HVDC", "800V", "1200V", "SiC waveguide", "electric vehicle SiC",
]
COMPANIES = [
    "Wolfspeed", "Infineon", "ROHM", "onsemi", "ON Semiconductor",
    "Coherent", "Navitas", "晶盛機電", "昇陽半導體",
]

_CTX = ssl.create_default_context()
_CTX.check_hostname = False
_CTX.verify_mode = ssl.CERT_NONE


# ── HTTP 工具函式 ──────────────────────────────────────────
def get(url: str) -> str:
    """發出 GET 請求，回傳 UTF-8 字串。"""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=TIMEOUT, context=_CTX) as r:
        return r.read().decode("utf-8", "replace")


# ── 資料來源組裝器 ─────────────────────────────────────────
def crossref(query: str, start: dt.date, end: dt.date, rows: int = 20) -> list[dict]:
    """以 Crossref API 檢索指定期間建檔／出版之論文。"""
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
    """組出 WIPO PATENTSCOPE 依公開日過濾之檢索網址。"""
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


def jstage_url(term: str, year: int, count: int = 30) -> str:
    """組出 J-STAGE 日文文獻檢索網址。"""
    params = {"service": "3", "text": term, "pubyearfrom": str(year), "count": str(count)}
    return "https://api.jstage.jst.go.jp/searchapi/do?" + urllib.parse.urlencode(params)


def gpatents_url(term: str, start: dt.date, end: dt.date) -> str:
    """組出 Google Patents XHR 檢索網址。"""
    q = chr(34)
    inner = (f"q={q}{term}{q}"
             f"&after=publication:{start:%Y%m%d}&before=publication:{end:%Y%m%d}")
    return "https://patents.google.com/xhr/query?url=" + urllib.parse.quote(inner, safe="")


# ── 檢索主邏輯 ────────────────────────────────────────────
def run_search(start: dt.date, end: dt.date) -> str:
    """執行檢索並回傳 Markdown 字串。"""
    lines = []
    lines.append(f"# SiC 檢索 {start} ~ {end}\n")
    lines.append(f"**執行時間：** {dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}\n")

    # ── 論文 ──
    lines.append("## 論文（Crossref）\n")
    seen: set[str] = set()
    for kw in KEYWORDS_EN:
        try:
            items = crossref(kw, start, end, rows=15)
        except Exception as e:
            lines.append(f"- [{kw}] 取得失敗：{type(e).__name__}（此環境可能無對外網路）\n")
            continue
        for it in items:
            low = it["title"].lower()
            if not any(t in low for t in ("sic", "silicon carbide", "carbide")):
                continue
            if it["doi"] in seen:
                continue
            seen.add(it["doi"])
            lines.append(f"- **{it['title']}**\n")
            lines.append(f"  - {it['journal']}｜{it['date']}\n")
            lines.append(f"  - {it['url']}\n")

    # ── 專利檢索入口 ──
    lines.append("\n## 專利檢索入口（依公開日精確過濾）\n\n")
    for term in ("silicon carbide", "SiC"):
        lines.append(f"- WIPO PATENTSCOPE 標題「{term}」：{patentscope_url('EN_TI', term, start, end)}\n")
    lines.append(f"- WIPO PATENTSCOPE 全文「silicon carbide」："
                 f"{patentscope_url('EN_ALLTXT', 'silicon carbide', start, end)}\n")
    q = chr(34)
    grant_expr = f"TTL/{q}silicon carbide{q} AND ISD/{start:%-m/%-d/%Y}->{end:%-m/%-d/%Y}"
    pub_expr = f"TTL/{q}carbide{q} AND PD/{end:%-m/%-d/%Y}"
    lines.append(f"- FPO 美國核准（標題含 silicon carbide）：{fpo_url(grant_expr, True)}\n")
    lines.append(f"- FPO 美國公開（標題含 carbide）：{fpo_url(pub_expr, False)}\n")
    lines.append(f"- Google Patents（注意索引延遲）：{gpatents_url('silicon carbide', start, end)}\n")
    lines.append(f"- J-STAGE（日文）：{jstage_url('炭化ケイ素', end.year)}\n")
    lines.append("- TIPO GPSS（需人工，Cloudflare 驗證）：https://tiponet.tipo.gov.tw/gpss2/gpsskmc/gpssbkm\n")

    # ── 廠商追蹤 ──
    lines.append("\n## 廠商追蹤\n")
    for c in COMPANIES:
        lines.append(f"- {c}: https://patents.google.com/?assignee={urllib.parse.quote(c)}\n")

    return "".join(lines)


# ── 輸出處理 ──────────────────────────────────────────────
def save_report(content: str, date_obj: dt.date) -> str:
    """將內容寫入 reports/{YYYY-MM-DD}/{YYYY-MM-DD}-SiC-檢索結果.md，回傳檔案路徑。"""
    folder = date_obj.strftime("%Y-%m-%d")
    out_dir = os.path.join("reports", folder)
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{folder}-SiC-檢索結果.md")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)
    return out_path


# ── 進入點 ────────────────────────────────────────────────
def main() -> int:
    ap = argparse.ArgumentParser(description="SiC 論文／專利自動檢索腳本")
    ap.add_argument("--days", type=int, default=7, help="往回搜幾天（預設 7）")
    ap.add_argument("--start", help="起始日期 YYYY-MM-DD")
    ap.add_argument("--end", help="結束日期 YYYY-MM-DD")
    ap.add_argument("--stdout", action="store_true", help="僅輸出至 stdout，不寫檔")
    a = ap.parse_args()

    end = dt.date.fromisoformat(a.end) if a.end else dt.date.today()
    start = dt.date.fromisoformat(a.start) if a.start else end - dt.timedelta(days=a.days)

    content = run_search(start, end)

    if a.stdout:
        print(content, end="")
    else:
        path = save_report(content, end)
        print(f"✅ 檢索結果已儲存：{path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
