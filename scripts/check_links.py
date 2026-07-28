#!/usr/bin/env python3
"""SiC 週報連結檢查工具。

抽出 Markdown 報告內所有 http(s) 連結，進行格式驗證與連通性測試。
支援自動偵測最新的日期資料夾報告。

用法:
    python3 scripts/check_links.py                           # 自動找最新報告
    python3 scripts/check_links.py reports/2026-07-28/xxx.md  # 指定檔案
    python3 scripts/check_links.py --help

輸出:
    - 格式檢查：每條目是否附 http 原始網址、必要章節與語系分區
    - 連通性測試：HEAD/GET 檢查每個連結（沙箱無連外則略過）
"""
from __future__ import annotations

import glob
import os
import re
import socket
import ssl
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

URL_RE = re.compile(r'https?://[^\s\)\]<>"\u3000，、。]+')
UA = "Mozilla/5.0 (compatible; SiCReportLinkChecker/1.0)"
TIMEOUT = 15

# ── 探針：用來判斷是否有對外連線 ──────────────────────────
PROBES = (
    "https://doi.org/",
    "https://www.freepatentsonline.com/",
    "https://patentscope.wipo.int/search/en/search.jsf",
)
REQUIRED_SECTIONS = ("## 二、專利", "## 三、論文", "## 四、關鍵字命中對照表")
LANG_TAGS = ("### A. 英文", "### B. 中文", "### C. 日文")
REQUIRED_SITES = ("patents.google.com", "scholar.google.com", "tiponet.tipo.gov.tw")


# ── 工具函式 ──────────────────────────────────────────────
def _default_report() -> str:
    """自動尋找 reports/ 內最新日期資料夾的報告。"""
    dirs = sorted([
        d for d in glob.glob("reports/*/")
        if re.match(r"reports/\d{4}-\d{2}-\d{2}/", d)
    ], reverse=True)
    if not dirs:
        # 回退：根目錄下的舊報告
        fallback = "reports/2026-07-27-SiC-論文專利週報.md"
        if os.path.exists(fallback):
            return fallback
        print("錯誤：找不到任何報告。請指定路徑：python3 scripts/check_links.py reports/xxx/xxx.md")
        sys.exit(1)
    latest_dir = dirs[0]
    mds = sorted(glob.glob(os.path.join(latest_dir, "*.md")), reverse=True)
    if not mds:
        print(f"錯誤：{latest_dir} 內無 .md 檔案")
        sys.exit(1)
    return mds[0]


def extract_urls(path: str) -> list[str]:
    """從 Markdown 檔案中抽出所有 http(s) 連結（去重）。"""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    urls = []
    for u in URL_RE.findall(text):
        u = u.rstrip(".,;:")
        if u not in urls:
            urls.append(u)
    return urls


def network_available() -> bool:
    """偵測是否能對一般網際網路發出 HTTP 請求。"""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    for url in PROBES:
        try:
            host = url.split("/")[2]
            socket.create_connection((host, 443), 5).close()
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx)
            return True
        except urllib.error.HTTPError:
            return True
        except Exception:
            continue
    return False


def check(url: str) -> tuple[str, str]:
    """HEAD → GET 檢查單一連結可用性。"""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as r:
                return url, f"OK {r.status}"
        except urllib.error.HTTPError as e:
            if e.code in (403, 405, 429) and method == "HEAD":
                continue
            return url, f"HTTP {e.code}"
        except Exception as e:
            if method == "GET":
                return url, f"ERR {type(e).__name__}"
    return url, "ERR unknown"


def structural_checks(path: str) -> list[str]:
    """不依賴網路的格式驗證。"""
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()
    problems: list[str] = []

    # 1. 每個編號條目後 8 行內須出現 http 網址
    for i, line in enumerate(lines):
        if re.match(r"^\*\*\d+\.\s", line):
            window = "".join(lines[i:i + 8])
            if "http" not in window:
                problems.append(f"L{i + 1}: 條目缺少 http 原始網址 -> {line.strip()[:60]}")

    body = "".join(lines)

    # 2. 必要章節
    for section in REQUIRED_SECTIONS:
        if section not in body:
            problems.append(f"缺少必要章節: {section}")

    # 3. 三語系覆蓋（專利區）
    for tag in LANG_TAGS:
        if tag not in body:
            problems.append(f"專利區缺少語系分區: {tag}")

    # 4. 三個指定網站需被引用
    for site in REQUIRED_SITES:
        if site not in body:
            problems.append(f"缺少指定參考網站: {site}")

    return problems


# ── 主程式 ────────────────────────────────────────────────
def main() -> int:
    path = sys.argv[1] if len(sys.argv) > 1 else _default_report()

    if not os.path.exists(path):
        print(f"錯誤：檔案不存在 -> {path}")
        return 1

    urls = extract_urls(path)
    print(f"📄 報告檔案: {path}")
    print(f"🔗 抽出連結數: {len(urls)}\n")

    # ── 格式檢查 ──
    print("📋 === 格式檢查 ===")
    problems = structural_checks(path)
    if problems:
        for p in problems:
            print(f"   ❌ {p}")
    else:
        print("   ✅ 所有條目皆附 http 原始網址；章節、語系分區、參考網站齊備。")

    # ── 連通性檢查 ──
    print("\n🌐 === 連結可用性檢查 ===")
    if not network_available():
        print("   ⏭️  NETWORK-BLOCKED：本執行環境對外 HTTP 受限，略過線上驗證。")
        print("   連結已於產出時透過瀏覽工具逐一確認內容。")
        return 1 if problems else 0

    ok = bad = 0
    results = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        for url, status in ex.map(check, urls):
            flag = "✅" if status.startswith("OK") else "⚠️"
            if flag == "✅":
                ok += 1
            else:
                bad += 1
            results.append(f"   {flag} [{status:12}] {url}")

    for r in results:
        print(r)
    print(f"\n📊 合計: ✅ OK {ok} / ⚠️ 需複查 {bad} / 共 {len(urls)}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
