import os
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

def create_docx_script():
    doc = Document()
    
    # Title
    title = doc.add_heading('TechInsight Final Project Presentation Script', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    doc.add_paragraph('Expected Duration: 3.5 - 4.5 minutes')
    doc.add_paragraph('Speaking Rate: Moderate, clear, and confident.\n')
    
    # Section 1
    doc.add_heading('[0:00 - 0:45] Introduction & Motivation', level=1)
    action_p = doc.add_paragraph()
    action_run = action_p.add_run('👉 [Action: 打開並停留在「首頁 (Home Page)」]')
    action_run.bold = True
    action_run.font.color.rgb = RGBColor(0, 112, 192) # Blue color for actions
    
    doc.add_paragraph('Good morning, Professor and classmates.')
    doc.add_paragraph('My name is [Your Name], and my student ID is F114118133.')
    doc.add_paragraph('Today, I am very excited to present my final project: "TechInsight - A Cross-Domain AI Analysis and Agentic AI Platform."')
    doc.add_paragraph('In today\'s era of information explosion, businesses and investors need smart systems that can proactively summarize key insights. My goal for this project was to build a comprehensive, one-stop dashboard. It starts from analyzing tech and financial news, and expands into entertainment and movie reviews, combining automated web scraping, NLP text analysis, and the latest LLM technologies.\n')

    # Section 2
    doc.add_heading('[0:45 - 1:30] Core Functionalities & Data Visualization', level=1)
    action_p = doc.add_paragraph()
    action_run = action_p.add_run('👉 [Action: 點擊上方選單切換至「公司 PK 分析 (/company-pk/)」或「熱門關鍵詞」頁面]')
    action_run.bold = True
    action_run.font.color.rgb = RGBColor(0, 112, 192)
    
    doc.add_paragraph('First, I successfully integrated all the requirements from our midterm project into this modern, Glassmorphism-style dashboard.')
    doc.add_paragraph('Building upon that foundation, I extended the capabilities by automatically crawling data from "TechNews". As you can see on the screen, the system can perform real-time "Company PKs" (Company Comparisons), company sentiment analysis, and keyword correlation analysis. All the data is beautifully visualized using ECharts, allowing users to grasp media trends and emotional impact at a glance.\n')

    # Section 3
    doc.add_heading('[1:30 - 2:45] The Core Highlight: Agentic AI & RAG', level=1)
    action_p = doc.add_paragraph()
    action_run = action_p.add_run('👉 [Action: 點擊右下角懸浮按鈕打開「AI 助理」，或是切換至「Agentic AI 助理 (/agent-chat/)」頁面]')
    action_run.bold = True
    action_run.font.color.rgb = RGBColor(0, 112, 192)
    
    doc.add_paragraph('Now, I\'d like to introduce the absolute core highlight of my project—the Agentic AI Assistant, which I implemented based on Week 14\'s materials.')
    doc.add_paragraph('Unlike a standard chatbot, this agent uses Gemini\'s Native Function Calling. This means the AI can autonomously decide whether it needs to use backend tools to answer your question. I integrated 8 different tools, including database querying, real-time web searching, and even stock price calculations.')
    doc.add_paragraph('Furthermore, I implemented RAG (Retrieval-Augmented Generation). The system converts news content into vector embeddings and stores them in the database, allowing the AI to perform highly accurate semantic searches based on user queries.')
    
    note_p = doc.add_paragraph()
    note_run = note_p.add_run('(Optional Note during demo): "Just a quick note: because this feature relies on the live Gemini API, it might occasionally experience slight delays or timeout errors due to API rate limits, but the underlying architecture is fully robust and functional."')
    note_run.italic = True
    note_run.font.color.rgb = RGBColor(255, 0, 0) # Red color for notes
    doc.add_paragraph('')

    # Section 4
    doc.add_heading('[2:45 - 3:30] Specialized Applications & LLM Generation', level=1)
    action_p = doc.add_paragraph()
    action_run = action_p.add_run('👉 [Action: 切換至「🎬 電影口碑分析 (/movie-analysis/)」頁面]')
    action_run.bold = True
    action_run.font.color.rgb = RGBColor(0, 112, 192)
    
    doc.add_paragraph('Moving beyond tech news, I developed a specialized app for Movie Sentiment Analysis. This feature cross-analyzes user reviews from different PTT boards—like the Movie board versus the Gossip board. It visually compares star ratings, volume trends, and word co-occurrences, highlighting the "sentiment gap" between different internet communities.')
    
    action_p2 = doc.add_paragraph()
    action_run2 = action_p2.add_run('👉 [Action: 切換至「AI 分析報告 (/llm-report/)」頁面]')
    action_run2.bold = True
    action_run2.font.color.rgb = RGBColor(0, 112, 192)
    
    doc.add_paragraph('Additionally, I built an LLM Report Generator. By simply entering a keyword, the system pulls real statistical data from our database and passes it to the LLM. The AI then automatically drafts a deep-dive, student-style insight report, presented on the frontend with a dynamic typewriter effect.\n')

    # Section 5
    doc.add_heading('[3:30 - 4:00] Architecture & Conclusion', level=1)
    action_p = doc.add_paragraph()
    action_run = action_p.add_run('👉 [Action: 切換至「📊 專案展示簡報 (/project-intro/)」頁面]')
    action_run.bold = True
    action_run.font.color.rgb = RGBColor(0, 112, 192)
    
    doc.add_paragraph('To wrap things up, I want to emphasize the robustness of the system architecture. To ensure this project runs perfectly in any environment without compatibility issues, I containerized the entire application—including the Django server and the PostgreSQL database—using Docker.')
    doc.add_paragraph('This means anyone can launch this complete, data-rich platform with just a single docker compose up command.')
    doc.add_paragraph('Thank you, Professor, for your guidance this semester, and thank you all for listening. I would be happy to answer any questions!')

    # Save
    save_path = os.path.join(os.path.dirname(__file__), '英文報告講稿.docx')
    doc.save(save_path)
    print(f"Docx saved to: {save_path}")

if __name__ == '__main__':
    create_docx_script()
