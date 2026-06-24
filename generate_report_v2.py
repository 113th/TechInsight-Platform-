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

    doc.add_heading('五、深度學習與文本分類技術 (第9部分 - 加分項)', level=1)
    doc.add_paragraph('針對老師要求的深度學習分類任務，我們採用了目前最先進的大型語言模型 (Gemini 1.5 系列) 進行 Zero-shot Classification (零樣本分類)。')
    doc.add_paragraph('在「AI 留言情緒推估」模組中，我們將數百篇未標記的新聞文本，精準分類並推估出「開心、生氣、難過、驚訝」等六大情緒指數。相比於傳統從頭訓練 BERT 模型需要耗費大量人工標記資料，導入 LLM 不僅省去了巨大的標記成本，且在處理複雜語意和網友反串留言時，展現出更高的準確率與靈活度。')
    
    doc.add_heading('六、LLM 報告生成與前端架構 (第7、8部分)', level=1)
    doc.add_paragraph('我們運用了 LLM 進行自動化報告生成 (/llm-report/)，只要輸入關鍵字，系統就會結合資料庫的數據統計，交由 AI 撰寫一份學生報告風格的深度洞察分析。前端介面則導入了 Vue.js 3 框架，實作了打字機效果與動態互動式組件，大幅提升使用者體驗。')
    
    doc.add_heading('七、專案執行指南', level=1)
    doc.add_paragraph('本專案擁有極高的完成度，為了讓助教與老師能完整檢視我們累積高達 900+ 篇 TechNews 新聞、400+ 筆 AI 情緒分析與 2300+ 筆 PTT 電影評論的豐富資料庫，本專案將連接至完整的本機 PostgreSQL 資料庫運行。')
    doc.add_paragraph('請助教於專案目錄下啟動虛擬環境後，執行指令 `python manage.py runserver`，接著於瀏覽器開啟 `http://localhost:8000/`，即可完整體驗所有的互動圖表與 Agentic AI 功能。')

    doc.add_paragraph('（註：因系統畫面精美，請參考報告後方的系統操作截圖展示。）')

    # 儲存
    report_path = os.path.join(os.path.dirname(__file__), '114_2_商業智慧與巨量資料分析_期末報告_F114118133_v2.docx')
    doc.save(report_path)
    print(f"Report successfully saved to {report_path}")

if __name__ == '__main__':
    create_report()
