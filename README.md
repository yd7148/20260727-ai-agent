# 20260727-ai-agent

碳化矽（SiC）論文與專利自動情蒐專案。

## 目錄結構

每次執行檢索及產出報告，均使用 **當日日期資料夾** 歸類：

```
reports/
├── 2026-07-27/              ← 首次報告（初始執行日）
│   ├── 2026-07-27-SiC-論文專利週報.md
│   └── ...（當日相關附檔）
├── 2026-07-28/              ← 第二次執行（本日）
│   └── 2026-07-28-SiC-論文專利週報.md
└── {YYYY-MM-DD}/            ← 後續每次執行均比照辦理
    └── {YYYY-MM-DD}-SiC-論文專利週報.md
```

## 內容

| 檔案 | 說明 |
|---|---|
| `reports/{日期}/` | 各次執行產出之日期歸檔資料夾 |
| [`docs/檢索式清單.md`](docs/檢索式清單.md) | **可直接複製貼上的檢索式**，涵蓋 TIPO GPSS、CNKI、萬方、PATENTSCOPE、Google Patents、FPO、Espacenet、Google Scholar、J-STAGE、Crossref 共 11 個平台、71 組檢索式 |
| `scripts/check_links.py` | 報告內所有 http(s) 連結的可用性與格式測試腳本 |
| `scripts/sic_search.py` | 可重複執行的檢索腳本（Crossref／WIPO PATENTSCOPE／FPO／J-STAGE） |

## 快速上手

- **要補台灣專利** → 開 [`docs/檢索式清單.md`](docs/檢索式清單.md) 第一節，複製檢索式貼進 TIPO GPSS 進階檢索
- **要補中文論文** → 同文件第二節（CNKI）／第三節（萬方）
- **要查最新一週全球專利** → 同文件第四節（WIPO PATENTSCOPE，唯一能精準用公開日過濾的免費庫）

## 資料來源

- Google Patents — https://patents.google.com/
- Google Scholar（等價替代：Crossref API）— https://scholar.google.com/
- 台灣 TIPO 全球專利檢索 GPSS — https://tiponet.tipo.gov.tw/gpss2/gpsskmc/gpssbkm
- WIPO PATENTSCOPE — https://patentscope.wipo.int/
- FreePatentsOnline（USPTO 公告／公開）— https://www.freepatentsonline.com/
- J-STAGE（日文文獻）— https://www.jstage.jst.go.jp/

## 執行方式

```bash
# 重新執行檢索（輸出到 reports/{今天日期}/）
python3 scripts/sic_search.py

# 指定日期範圍
python3 scripts/sic_search.py --start YYYY-MM-DD --end YYYY-MM-DD

# 測試報告連結
python3 scripts/check_links.py reports/{日期}/{日期}-SiC-論文專利週報.md
```
