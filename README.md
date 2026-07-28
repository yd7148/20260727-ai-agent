# 20260727-ai-agent

碳化矽（SiC）論文與專利自動情蒐專案。

## 目錄結構

```
reports/                         ← 各期報告（按日期資料夾歸類）
├── 2026-07-27/                  ← 首次報告（初始執行日）
│   └── 2026-07-27-SiC-論文專利週報.md
├── 2026-07-28/                  ← 第二次執行
│   └── 2026-07-28-SiC-論文專利週報.md
└── {YYYY-MM-DD}/                ← 後續每次執行均比照辦理
    └── {YYYY-MM-DD}-SiC-論文專利週報.md

docs/
├── 檢索式清單.md                ← 可直接複製貼上的 11 平台 71 組檢索式
└── ...（其他參考文件）

scripts/
├── sic_search.py                ← 自動檢索腳本（輸出到 reports/{今天日期}/）
└── check_links.py               ← 報告連結測試腳本（自動找最新報告）
```

## 檔案說明

| 類別 | 檔案 | 說明 |
|------|------|------|
| 📊 報告 | `reports/{日期}/{日期}-SiC-論文專利週報.md` | 每週 SiC 論文／專利清單（繁體中文、含原始網址） |
| 📚 文件 | `docs/檢索式清單.md` | TIPO GPSS、CNKI、萬方、PATENTSCOPE、Google Patents、FPO、Espacenet、Google Scholar、J-STAGE、Crossref 共 11 個平台、71 組檢索式 |
| ⚙️ 腳本 | `scripts/sic_search.py` | 可重複執行之檢索腳本，自動日期歸檔 |
| ⚙️ 腳本 | `scripts/check_links.py` | 報告內所有 http(s) 連結之格式驗證與連通性測試 |
| 📖 根目錄 | `README.md` | 本說明文件 |

## 快速上手

```bash
# 1. 自動檢索（輸出到 reports/{今天日期}/）
python3 scripts/sic_search.py

# 2. 指定日期範圍
python3 scripts/sic_search.py --start 2026-07-20 --end 2026-07-27

# 3. 測試報告連結（自動找最新報告）
python3 scripts/check_links.py

# 4. 指定測試某份報告
python3 scripts/check_links.py reports/2026-07-28/2026-07-28-SiC-論文專利週報.md
```

- **要補台灣專利** → 開 `docs/檢索式清單.md` 第一節，複製檢索式貼進 TIPO GPSS 進階檢索
- **要補中文論文** → 同文件第二節（CNKI）／第三節（萬方）
- **要查最新一週全球專利** → 同文件第四節（WIPO PATENTSCOPE，唯一能精準用公開日過濾的免費庫）

## 資料來源

- Google Patents — https://patents.google.com/
- Google Scholar（等價替代：Crossref API）— https://scholar.google.com/
- 台灣 TIPO 全球專利檢索 GPSS — https://tiponet.tipo.gov.tw/gpss2/gpsskmc/gpssbkm
- WIPO PATENTSCOPE — https://patentscope.wipo.int/
- FreePatentsOnline（USPTO 公告／公開）— https://www.freepatentsonline.com/
- J-STAGE（日文文獻）— https://www.jstage.jst.go.jp/
