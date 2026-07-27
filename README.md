# 20260727-ai-agent

碳化矽（SiC）論文與專利自動情蒐專案。

## 內容

| 檔案 | 說明 |
|---|---|
| [`reports/2026-07-27-SiC-論文專利週報.md`](reports/2026-07-27-SiC-論文專利週報.md) | 主要交付：2026-07-20 ～ 2026-07-27 一週內 SiC 相關論文／專利清單（繁體中文、含原始網址） |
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

## 測試

```bash
python3 scripts/check_links.py reports/2026-07-27-SiC-論文專利週報.md
```
