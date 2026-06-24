import os
import json
import sqlite3
import numpy as np
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv
from google import genai

from app_dashboard.models import KeywordRank, PersonRank, NewsData, MovieReview

# Dynamically locate the financial_news.db from the app directory
DB_PATH = str(Path(__file__).resolve().parent / 'db' / 'financial_news.db')
EMBED_MODEL = 'gemini-embedding-001'

def get_genai_client() -> genai.Client:
    """取得 API Key 并初始化 Google GenAI SDK 客戶端。"""
    api_key = os.environ.get('GEMINI_API_KEY')
    if not api_key:
        raise ValueError('環境變數中找不到 GEMINI_API_KEY，請確認 .env 檔案設置與金鑰正確性。')
    return genai.Client(api_key=api_key)

def embed_texts(texts: List[str]) -> np.ndarray:
    """呼叫 Gemini Embedding API 將文本陣列轉換為 3072 維度特徵向量矩陣。"""
    client = get_genai_client()
    response = client.models.embed_content(
        model=EMBED_MODEL,
        contents=texts,
    )
    return np.array([emb.values for emb in response.embeddings], dtype=np.float32)

def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """計算兩個 NumPy 高維向量的餘弦相似度。"""
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)

def load_all_chunks_with_metadata() -> List[Dict[str, Any]]:
    """透過 SQL JOIN 一次性從資料庫載入所有新聞分塊與 Metadata。"""
    if not os.path.exists(DB_PATH):
        print(f"【錯誤】資料庫檔案不存在: {DB_PATH}")
        raise FileNotFoundError(f"找不到資料庫檔案: {DB_PATH}。請確認資料庫已正確生成。")
        
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        SELECT 
            nc.id, 
            nc.news_id, 
            nc.chunk_index, 
            nc.chunk_content, 
            nc.embedding, 
            n.category, 
            n.link
        FROM news_chunks nc
        JOIN news n ON nc.news_id = n.id
    """)
    rows = cur.fetchall()
    conn.close()
    
    results = []
    for r in rows:
        results.append({
            'chunk_id': r[0],
            'news_id': r[1],
            'chunk_index': r[2],
            'chunk_content': r[3],
            'embedding': np.array(json.loads(r[4]), dtype=np.float32),
            'category': r[5],
            'link': r[6]
        })
    return results

load_dotenv()

def get_top_keywords(category: str = '全部', topk: int = 5) -> list:
    """Get the top keywords and their frequencies for a specific news category.

    Args:
        category: The news category (e.g., '全部', '政治', '科技', '運動', '半導體').
        topk: The number of top keywords to return. Default is 5.
    """
    print(f"\n[Agent Tool Execution] 正在執行 get_top_keywords(category='{category}', topk={topk})...")
    
    # 模糊比對類別，因為資料庫可能是「尖端科技」而使用者講「科技」
    if '科技' in category and category != '尖端科技':
        category = '尖端科技'
    
    queryset = KeywordRank.objects.all()
    if category and category != '全部':
        queryset = queryset.filter(category=category)
    
    # Aggregate counts if there are duplicates for same keyword
    keywords = queryset.order_by('-count')[:topk]
    
    result = [{'keyword': k.keyword, 'frequency': k.count} for k in keywords]
    if not result:
        # 如果找不到特定類別，改找「全部」
        print("[Agent Tool Execution] 找不到特定類別，改用'全部'搜尋...")
        keywords = KeywordRank.objects.all().order_by('-count')[:topk]
        result = [{'keyword': k.keyword, 'frequency': k.count, 'note': ' fallback to 全部'} for k in keywords]

    print(f"[Agent Tool Execution] get_top_keywords 執行完畢，取得 {len(result)} 筆資料。\n")
    return result

def get_top_persons(category: str = '全部', topk: int = 3) -> list:
    """Get the most frequently mentioned people in a specific news category.

    Args:
        category: The news category (e.g., '全部', '政治', '科技', '運動').
        topk: The number of top people to return. Default is 3.
    """
    print(f"\n[Agent Tool Execution] 正在執行 get_top_persons(category='{category}', topk={topk})...")
    
    if '科技' in category and category != '尖端科技':
        category = '尖端科技'

    queryset = PersonRank.objects.all()
    if category and category != '全部':
        queryset = queryset.filter(category=category)
        
    persons = queryset.order_by('-count')[:topk]
    
    result = [{'person': p.person_name, 'frequency': p.count} for p in persons]
    if not result:
        print("[Agent Tool Execution] 找不到特定類別人物，改用'全部'搜尋...")
        persons = PersonRank.objects.all().order_by('-count')[:topk]
        result = [{'person': p.person_name, 'frequency': p.count, 'note': ' fallback to 全部'} for p in persons]

    print(f"[Agent Tool Execution] get_top_persons 執行完畢，取得 {len(result)} 筆資料。\n")
    return result

def get_latest_article_by_keyword(keyword: str, category: Optional[str] = None, max_chars: int = 1500) -> dict:
    """Get the latest article containing a keyword, optionally filtered by category.

    Args:
        keyword: The keyword to search in article content.
        category: Optional news category filter.
        max_chars: Max characters of content to return to the model.
    """
    print(f"\n[Agent Tool Execution] 正在執行 get_latest_article_by_keyword(keyword='{keyword}')...")

    queryset = NewsData.objects.filter(content__contains=keyword)
    if category and category != '全部':
        queryset = queryset.filter(category=category)

    article = queryset.order_by("-date").first()
    if not article:
        return {"error": "No article found for the given keyword."}

    content = article.content or ""
    if max_chars and len(content) > int(max_chars):
        content = content[: int(max_chars)] + "..."

    return {
        "date": article.date.isoformat() if article.date else None,
        "category": article.category,
        "title": article.title,
        "content": content,
        "link": article.link,
    }

def search_and_read_web(query: str) -> str:
    """
    使用關鍵字搜尋網路資訊，並讀取最相關網頁的內容摘要。
    適合用來查詢最新的網路資訊或外部即時新聞（例如：今日新聞、最新科技動態）。
    """
    print(f"\n[Agent Tool] 執行 DuckDuckGo 搜尋: '{query}'")
    try:
        from duckduckgo_search import DDGS
        results = DDGS().text(query, max_results=3)
        if results:
            formatted_results = []
            for r in results:
                formatted_results.append(f"標題: {r.get('title')}\n連結: {r.get('href')}\n摘要: {r.get('body')}")
            return "\n\n".join(formatted_results)
    except Exception as e:
        print(f"DuckDuckGo 搜尋失敗 ({str(e)})")

    return (
        f"【系統通知：當前外部搜尋引擎 API 連線異常。】\n"
        f"無法即時連網抓取關於「{query}」的最新網頁內容。\n"
        f"請助理（LLM）委婉向使用者說明目前無法即時連網更新資訊，"
        f"並嘗試根據你現有的知識庫提供協助。"
    )

def search_financial_news(query: str) -> str:
    """當使用者詢問關於台灣財經新聞、半導體產業動態、特定公司（如台積電、聯發科、鴻海）的具體時程、產品特色、重大公告或注意事項時，請使用此工具進行語意資料檢索。

    Args:
        query: 檢索的關鍵字或語意問句。
    """
    print(f"【工具調用】search_financial_news 收到檢索請求: '{query}'")
    try:
        # 1. 取得問句之向量
        query_vec = embed_texts([query])[0]
        
        # 2. 載入資料庫內所有分塊
        all_items = load_all_chunks_with_metadata()
        
        scored_items = []
        for item in all_items:
            sim_score = cosine_similarity(query_vec, item['embedding'])
            scored_items.append((sim_score, item))
            
        scored_items.sort(key=lambda x: x[0], reverse=True)
        
        # 4. 整理前 3 筆最相關片段
        results = []
        for score, item in scored_items[:3]:
            results.append(
                f"【來源: {item['news_id']}】(分類: {item['category']})\n"
                f"內容片段: {item['chunk_content']}\n"
                f"來源網址: {item['link']}"
            )
        return "\n\n---\n\n".join(results)
    except Exception as e:
        return f"【錯誤】search_financial_news 檢索失敗: {str(e)}"

def list_news_by_category(category: str) -> str:
    """當使用者需要列出特定分類（如『半導體產業』、『IC設計』、『科技伺服器』、『封測與元件』、『綠能與基礎設施』）的所有新聞標題、編號與連結時，請使用此工具。此工具會直接從 SQL 資料庫進行分類精確過濾。

    Args:
        category: 新聞分類名稱，例如『IC設計』。
    """
    print(f"【工具調用】list_news_by_category 收到分類查詢請求: '{category}'")
    try:
        if not os.path.exists(DB_PATH):
            raise FileNotFoundError(f"找不到資料庫檔案: {DB_PATH}")
            
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        # 直接使用 SQL 精確篩選分類
        cur.execute("SELECT id, link, SUBSTR(content, 1, 60) FROM news WHERE category = ?", (category,))
        rows = cur.fetchall()
        conn.close()
        
        if not rows:
            return f"【提示】目前資料庫中找不到分類為『{category}』的新聞。"
        
        results = []
        for r in rows:
            results.append(
                f"新聞編號: {r[0]} | 引用連結: {r[1]}\n"
                f"新聞簡介: {r[2]}..."
            )
        return "\n\n---\n\n".join(results)
    except Exception as e:
        return f"【錯誤】list_news_by_category 執行失敗: {str(e)}"

def calculate_stock_target_price(eps: float, pe_ratio: float) -> str:
    """當使用者需要計算估值、合理股價，或是預估每股盈餘 (EPS) 與合理本益比 (PE Ratio) 進行股價計算時，請使用此工具。

    Args:
        eps: 每股盈餘 (Earnings Per Share)。
        pe_ratio: 合理本益比 (Price-to-Earnings Ratio)。
    """
    print(f"【工具調用】calculate_stock_target_price 收到股價計算請求: eps={eps}, pe_ratio={pe_ratio}")
    try:
        target_price = eps * pe_ratio
        return (
            f"【計算結果】合理目標價為 {target_price:.2f} 元。\n"
            f"計算公式：每股盈餘 (EPS) {eps} 元 * 合理本益比 (P/E Ratio) {pe_ratio} 倍。"
        )
    except Exception as e:
        return f"【錯誤】calculate_stock_target_price 計算失敗: {str(e)}"

def search_movie_reviews(keyword: str = "", movie_name: str = "") -> str:
    """當使用者詢問關於電影評價、影評、好雷負雷，或是特定電影的網友看法與討論時，請使用此工具。
    
    Args:
        keyword: 檢索的關鍵字或評論內容（例如：好看、難看、感人）。如果只是想看某部電影的整體評價，可以傳空字串。
        movie_name: 指定的電影名稱（例如：沙丘：第二部、排球少年）。若無指定則傳空字串。
    """
    print(f"【工具調用】search_movie_reviews 收到請求: keyword='{keyword}', movie_name='{movie_name}'")
    try:
        queryset = MovieReview.objects.all()
        if movie_name:
            queryset = queryset.filter(movie_name__icontains=movie_name)
        if keyword:
            queryset = queryset.filter(content__icontains=keyword)
        
        # 取得最新的 20 筆
        reviews = queryset.order_by('-date')[:20]
        
        if not reviews:
            return "【提示】目前資料庫中找不到符合條件的電影評論。"
            
        results = []
        for r in reviews:
            results.append(
                f"電影: {r.movie_name} | 看板: {r.platform} | 星級: {r.rating}星 ({r.sentiment})\n"
                f"內容: {r.content}"
            )
        return "\n\n---\n\n".join(results)
    except Exception as e:
        return f"【錯誤】search_movie_reviews 執行失敗: {str(e)}"
