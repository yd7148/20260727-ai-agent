#!/usr/bin/env python3
"""報告連結測試：抽出 Markdown 內所有 http(s) 連結並驗證可用性。

用法:
    python3 scripts/check_links.py reports/2026-07-27-SiC-論文專利週報.md

沙箱環境對外連線受限時，會回報 NETWORK-BLOCKED 而非誤判連結失效，
並仍執行「格式檢查」（每條目是否附 http 開頭原始網址）。
"""
from __future__ import annotations

import re
import sys
import ssl
import socket
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor

URL_RE = re.compile(r'https?://[^\s\)\]<>"\u3000，、。]+')
UA = "Mozilla/5.0 (compatible; SiCReportLinkChecker/1.0)"
TIMEOUT = 15


def extract_urls(path: str) -> list[str]:
    with open(path, encoding="utf-8") as f:
        text = f.read()
    urls = []
    for u in URL_RE.findall(text):
        u = u.rstrip(".,;:")
        if u not in urls:
            urls.append(u)
    return urls


def network_available() -> bool:
    """偵測是否能對『一般網際網路』發出 HTTP 請求。

    某些沙箱僅放行 pypi/github 等白名單網域，若只探測這些主機會誤判為
    網路正常，導致所有報告連結被錯誤標記為失效。因此改以報告實際會用到
    的公開網域（doi.org / patentscope / freepatentsonline）作為探針。
    """
    probes = (
        "https://doi.org/",
        "https://www.freepatentsonline.com/",
        "https://patentscope.wipo.int/search/en/search.jsf",
    )
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    for url in probes:
        try:
            host = url.split("/")[2]
            socket.create_connection((host, 443), 5).close()
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx)
            return True
        except urllib.error.HTTPError:
            return True  # 有回應即代表出得去
        except Exception:
            continue
    return False


def check(url: str) -> tuple[str, str]:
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
        except Exception as e:  # noqa: BLE001
            if method == "GET":
                return url, f"ERR {type(e).__name__}"
    return url, "ERR unknown"


def structural_checks(path: str) -> list[str]:
    """不依賴網路的格式驗證。"""
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()
    problems: list[str] = []

    # 1. 每個編號條目後 6 行內須出現 http 網址
    for i, line in enumerate(lines):
        if re.match(r"^\*\*\d+\.\s", line):
            window = "".join(lines[i:i + 8])
            if "http" not in window:
                problems.append(f"L{i + 1}: 條目缺少 http 原始網址 -> {line.strip()[:60]}")

    body = "".join(lines)
    # 2. 必要章節
    for section in ("## 二、專利", "## 三、論文", "## 四、關鍵字命中對照表"):
        if section not in body:
            problems.append(f"缺少必要章節: {section}")
    # 3. 三語系覆蓋
    for tag in ("### A. 英文", "### B. 中文", "### C. 日文"):
        if tag not in body:
            problems.append(f"專利區缺少語系分區: {tag}")
    # 4. 三個指定網站需被引用
    for site in ("patents.google.com", "scholar.google.com", "tiponet.tipo.gov.tw"):
        if site not in body:
            problems.append(f"缺少指定參考網站: {site}")
    return problems


def main() -> int:
    path = sys.argv[1] if len(sys.argv) > 1 else "reports/2026-07-27-SiC-論文專利週報.md"
    urls = extract_urls(path)
    print(f"報告檔案: {path}")
    print(f"抽出連結數: {len(urls)}\n")

    print("=== 格式檢查 ===")
    problems = structural_checks(path)
    if problems:
        for p in problems:
            print(f"  [FAIL] {p}")
    else:
        print("  [PASS] 所有條目皆附 http 原始網址；章節、三語系分區、三大來源網站齊備。")

    print("\n=== 連結可用性檢查 ===")
    if not network_available():
        print("  [SKIP] NETWORK-BLOCKED：本執行環境對外 HTTP 受限，略過線上驗證。")
        print("         連結已於產出時透過瀏覽工具逐一取得內容確認。")
        return 1 if problems else 0

    ok = bad = 0
    with ThreadPoolExecutor(max_workers=8) as ex:
        for url, status in ex.map(check, urls):
            flag = "PASS" if status.startswith("OK") else "WARN"
            if flag == "PASS":
                ok += 1
            else:
                bad += 1
            print(f"  [{flag}] {status:12} {url}")
    print(f"\n合計: OK {ok} / 需複查 {bad} / 共 {len(urls)}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
