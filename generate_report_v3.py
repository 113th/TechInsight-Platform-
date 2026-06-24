from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
import os

def create_report():
    doc = Document()
    
    # 標題
    title = doc.add_heading('114-2 商業智慧與巨量資料分析 期末報告專案', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # 基本資料
    doc.add_paragraph('學號：F114118133')
    doc.add_paragraph('專題名稱：TechInsight 輿情智庫 - 跨界 AI 分析與 Agentic AI 應用平台')
    
    doc.add_heading('專案目標與動機', level=1)
    doc.add_paragraph('現代資訊爆炸，企業與投資人需要能主動摘要重點的智能系統。本專案從「科技財經新聞」出發，延伸至「娛樂電影口碑」領域，整合自動爬蟲排程、NLP 文本分析、LLM 報告生成與 RAG 語意搜尋，打造一站式全方位輿情分析儀表板。')
    
    doc.add_heading('一、符合基本要求 (第1、2部分)', level=1)
    doc.add_paragraph('1. 整合期中考作品：系統已將「熱門關鍵詞」、「熱門人物」、「關聯分析」等功能完美整合至側邊欄選單中。')
    doc.add_paragraph('2. 期中後功能延伸：我們自動爬取了 TechNews 科技新報資料，完成了「公司聲量分析」、「公司 PK 對決」、「關鍵字情緒分析」與「雙關鍵字相關性分析」。')
    
    doc.add_heading('二、技術棧與功用 (Tech Stack)', level=1)
    doc.add_paragraph('本專案整合了現代網頁開發與先進 AI 技術，以下為核心使用的技術與其在專案中的具體功用：')
    
    techs = [
        ('Python / Django', '後端核心框架，負責處理所有 API 請求、資料庫路由、後台邏輯與頁面渲染。'),
        ('JavaScript & Vue.js 3', '前端核心框架，用於處理 Agentic AI 聊天室的打字機效果、動態資料綁定與互動式組件，提供流暢的使用者體驗。'),
        ('Tailwind CSS', '前端樣式庫，負責全站的 UI 設計，實作了 Glassmorphism（玻璃擬物化）、漸層色彩與響應式深色主題。'),
        ('ECharts / Chart.js', '強大的視覺化套件，用於繪製資料分析的各類圖表（如長條圖、圓餅圖、散佈圖與網路關聯圖）。'),
        ('Gemini 2.5 Flash & Embedding', '專案的核心 AI 大腦。Flash 模型負責「AI 留言情緒推估」與「自動報告生成」；Embedding 則用於將新聞文本轉化為高維度向量。'),
        ('RAG 語意搜尋', '結合 Embedding 技術，實作檢索增強生成 (Retrieval-Augmented Generation)，讓 Agentic AI 聊天室能根據資料庫內的真實新聞進行精準回答，避免幻覺。'),
        ('APScheduler', '背景任務排程套件，負責設定每日凌晨自動觸發背景爬蟲程式，實現資料庫的自動化更新。'),
        ('SQLite / PostgreSQL', '專案關聯式資料庫，負責儲存高達 900+ 篇新聞、2300+ 筆電影評論與所有 AI 分析的歷史數據。'),
        ('BeautifulSoup', '網頁爬蟲解析套件，用於拆解 TechNews 科技新報與 PTT 電影版、八卦版的 HTML 結構，精準抽取內文與留言。'),
        ('DuckDuckGo API', '為 Agentic AI 提供即時上網搜尋的能力，讓助理能查詢資料庫以外的最新時事。'),
        ('Jieba 斷詞', '中文自然語言處理工具，負責將長篇新聞內文進行斷詞處理，用於關鍵字萃取與詞頻計算。'),
        ('SciPy / NumPy / Pandas', '資料科學三大核心套件，負責大量的資料清理、數據聚合與雙關鍵字關聯性（皮爾森相關係數）的複雜數學計算。')
    ]
    for tech, desc in techs:
        p = doc.add_paragraph()
        runner = p.add_run(f'• {tech}：')
        runner.bold = True
        p.add_run(desc)

    doc.add_heading('三、專案統整展示網頁 (第6部分)', level=1)
    doc.add_paragraph('我們特別製作了專屬的專案展示頁面 (/project-intro/)，採用現代化的深色玻璃透視風格，清楚羅列了專案架構、技術棧、週次功能對照表，以及三大核心亮點。')
    
    doc.add_heading('四、Agentic AI 與 RAG 實作 (第3、4部分 - 加分項)', level=1)
    doc.add_paragraph('本專案最核心的亮點是導入了 Agentic AI 聊天室 (第14週)。我們利用了 Gemini Native Function Calling 技術，讓 AI 能夠根據使用者的提問，自主決定是否需要呼叫 8 種不同的後端分析工具（包含關鍵字查詢、上網搜尋、股價計算等）。')
    
    doc.add_heading('五、特色分析 App (第5部分 - 加分項)', level=1)
    doc.add_paragraph('我們實作了兩個強大的特色功能：')
    doc.add_paragraph('1. AI 留言情緒推估 (W13)：爬蟲自動抓取新聞後，直接由 AI 推測網友可能產生的 6 種情緒反應。')
    doc.add_paragraph('2. 電影口碑落差分析 (W18)：這也是期末專題的亮點。我們跨界分析 PTT 電影版與八卦版對同一部電影的評價落差，包含星級分佈對比、聲量趨勢與共現分析。')

    doc.add_heading('六、深度學習與文本分類技術 (第9部分 - 加分項)', level=1)
    doc.add_paragraph('針對老師要求的深度學習分類任務，我們採用了目前最先進的大型語言模型 (Gemini 1.5 系列) 進行 Zero-shot Classification (零樣本分類)。')
    doc.add_paragraph('在「AI 留言情緒推估」模組中，我們將數百篇未標記的新聞文本，精準分類並推估出「開心、生氣、難過、驚訝」等六大情緒指數。相比於傳統從頭訓練 BERT 模型需要耗費大量人工標記資料，導入 LLM 不僅省去了巨大的標記成本，且在處理複雜語意和網友反串留言時，展現出更高的準確率與靈活度。')
    
    doc.add_heading('七、LLM 報告生成與前端架構 (第7、8部分)', level=1)
    doc.add_paragraph('我們運用了 LLM 進行自動化報告生成 (/llm-report/)，只要輸入關鍵字，系統就會結合資料庫的數據統計，交由 AI 撰寫一份學生報告風格的深度洞察分析。')
    
    doc.add_heading('八、專案執行指南', level=1)
    doc.add_paragraph('為了讓助教與老師能完整檢視我們累積的豐富資料庫，本專案將連接至完整的本機資料庫運行。')
    doc.add_paragraph('請助教於專案目錄下啟動虛擬環境後，執行指令 `python manage.py runserver`，接著於瀏覽器開啟 `http://localhost:8000/`，即可完整體驗所有的互動圖表與 Agentic AI 功能。')

    doc.add_paragraph('（註：因系統畫面精美，請參考報告後方的系統操作截圖展示。）')

    # 儲存
    report_path = os.path.join(os.path.dirname(__file__), '114_2_商業智慧與巨量資料分析_期末報告_F114118133_v3.docx')
    doc.save(report_path)
    print(f"Report successfully saved to {report_path}")

if __name__ == '__main__':
    create_report()
