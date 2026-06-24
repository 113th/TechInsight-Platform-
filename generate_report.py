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
    
    doc.add_heading('二、專案統整展示網頁 (第6部分)', level=1)
    doc.add_paragraph('我們特別製作了專屬的專案展示頁面 (/project-intro/)，採用現代化的深色玻璃透視 (Glassmorphism) 風格，清楚羅列了專案架構、技術棧、週次功能對照表，以及三大核心亮點。')
    
    doc.add_heading('三、Agentic AI 與 RAG 實作 (第3、4部分 - 加分項)', level=1)
    doc.add_paragraph('本專案最核心的亮點是導入了 Agentic AI 聊天室 (第14週)。我們利用了 Gemini Native Function Calling 技術，讓 AI 能夠根據使用者的提問，自主決定是否需要呼叫 8 種不同的後端分析工具（包含關鍵字查詢、上網搜尋、股價計算等）。')
    doc.add_paragraph('同時，我們也結合了 Gemini Embedding 實作 RAG (檢索增強生成)，將新聞內文進行向量化後存入資料庫，實現用語意搜尋相關新聞的功能。')
    
    doc.add_heading('四、特色分析 App (第5部分 - 加分項)', level=1)
    doc.add_paragraph('我們實作了兩個強大的特色功能：')
    doc.add_paragraph('1. AI 留言情緒推估 (W13)：爬蟲自動抓取新聞後，直接由 AI 推測網友可能產生的 6 種情緒反應。')
    doc.add_paragraph('2. 電影口碑落差分析 (W18)：這也是期末專題的亮點。我們跨界分析 PTT 電影版與八卦版對同一部電影的評價落差，包含星級分佈對比、聲量趨勢與共現分析。')
    
    doc.add_heading('五、LLM 報告生成與其他應用 (第7、8部分)', level=1)
    doc.add_paragraph('我們運用了 LLM 進行自動化報告生成 (/llm-report/)，只要輸入關鍵字，系統就會結合資料庫的數據統計，交由 AI 撰寫一份學生報告風格的深度洞察分析。前端介面則搭配 Vue.js 實作了打字機效果與互動式組件。')
    
    doc.add_heading('六、專案執行指南', level=1)
    doc.add_paragraph('為了確保專案可以百分之百在任何環境正常運行，本專案已全面導入 Docker。助教與老師只需安裝 Docker Desktop，執行 `docker compose up -d --build` 即可一鍵啟動 PostgreSQL 資料庫與 Django 伺服器，並於 localhost:8000 檢視成果。')

    doc.add_paragraph('（註：因系統畫面精美，請參考報告後方的系統操作截圖展示。）')

    # 儲存
    report_path = os.path.join(os.path.dirname(__file__), '114_2_商業智慧與巨量資料分析_期末報告_F114118133.docx')
    doc.save(report_path)
    print(f"Report successfully saved to {report_path}")

if __name__ == '__main__':
    create_report()
