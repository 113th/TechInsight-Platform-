# TechInsight 商業智慧與巨量資料分析平台

![TechInsight Banner](https://img.shields.io/badge/Status-Completed-success) ![Django](https://img.shields.io/badge/Framework-Django_6.0-092E20?logo=django) ![Docker](https://img.shields.io/badge/Deployment-Docker-2496ED?logo=docker) ![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL-316192?logo=postgresql)

TechInsight 是一個跨領域的 AI 輿情分析與 Agentic AI 互動平台。本專案從「科技財經新聞」出發，延伸至「娛樂電影口碑」領域，整合了自動爬蟲排程、NLP 文本分析、LLM 報告生成與 RAG 語意搜尋，旨在打造一站式的全方位輿情分析儀表板。

## ✨ 核心亮點功能

### 1. 🤖 Agentic AI 助理 (Native Function Calling)
內建強大的 AI 助理，能根據使用者提問自主決定呼叫 8 種不同的後端工具（包含關鍵字查詢、上網即時搜尋、股價查詢計算等），並結合 **RAG (檢索增強生成)** 技術進行精準的語意回答。

### 2. 📊 現代化輿情儀表板 (Glassmorphism UI)
- **公司 PK 對決**：自動化分析新聞聲量與情緒分佈，比較台積電、輝達、聯發科等科技巨頭的媒體曝光度。
- **動態視覺化**：整合 ECharts 提供熱門關鍵詞、關聯分析與情緒趨勢圖表。

### 3. 🎬 跨界電影口碑分析
突破財經新聞框架，針對 PTT 電影版與八卦版進行同一部電影的評價落差分析，挖掘不同網路社群間的「情緒斷層 (Sentiment Gap)」。

### 4. 📝 LLM 深度洞察報告生成
只需輸入關鍵字，系統便會自動彙整資料庫統計數據，交由大語言模型 (Gemini) 撰寫一份學生報告風格的深度洞察，並搭配前端動態打字機效果呈現。

## 🛠️ 技術架構 (Tech Stack)

- **Backend**: Python 3.12, Django 6.0, APScheduler, Pandas
- **Frontend**: HTML5, Tailwind CSS v3, Vue.js 3, ECharts
- **AI & NLP**: Google Gemini API, LangChain (RAG), SnowNLP/Jieba
- **Database**: PostgreSQL
- **Deployment**: Docker, Docker Compose, Gunicorn

## 🚀 快速啟動 (Quick Start)

本專案已全面導入 Docker，無論在哪個作業系統，只需一鍵即可啟動完整的服務與資料庫。

### 前置作業
1. 安裝 [Docker Desktop](https://www.docker.com/products/docker-desktop/)
2. 複製專案中的 `.env.example` 並重新命名為 `.env`，接著填入您的 `GEMINI_API_KEY`：
   ```bash
   cp .env.example .env
   # 打開 .env 並填入 Gemini API Key
   ```

### 啟動專案
在專案根目錄（包含 `docker-compose.yml` 的資料夾）中執行：
```bash
docker compose up -d --build
```

等待容器啟動後，開啟瀏覽器造訪：
👉 **http://localhost:8000/**

*(註：本專案已包含一份完整的 `data_dump.backup`，Docker 啟動時會自動載入過去爬取的新聞與電影評論，無須重新爬取即可體驗完整功能！)*
