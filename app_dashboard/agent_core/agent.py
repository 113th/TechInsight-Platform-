import os
from google import genai
from google.genai import types

from app_dashboard.agent_core.tools import (
    get_top_keywords,
    get_top_persons,
    get_latest_article_by_keyword,
    search_and_read_web,
    search_financial_news,
    list_news_by_category,
    calculate_stock_target_price,
    search_movie_reviews,
)

def run_agent_native_function_calling(user_message: str):
    """
    Phase 1: Native Gemini Function Calling
    """
    from dotenv import load_dotenv
    load_dotenv()
    
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return "錯誤：找不到 GEMINI_API_KEY，請確認 .env 設定。"

    system_instruction = (
        "你是專業的科技與娛樂輿情分析專家（TechInsight Agent）。你具備搜尋網路、分析資料庫趨勢與情緒判斷的能力。\n"
        "- 當使用者詢問關於「電影評價」、「網友對某部電影的看法」、「好雷負雷」等電影口碑相關問題時，呼叫 `search_movie_reviews`（這是一個 RAG 工具，能從本地資料庫調出真實的 PTT 評論）。\n"
        "- 查詢熱門關鍵字或議題時，呼叫 `get_top_keywords`。\n"
        "- 查詢熱門關鍵人物時，呼叫 `get_top_persons`。\n"
        "- 當需要查詢資料庫中關於某關鍵字的『最新一篇文章』全文時，呼叫 `get_latest_article_by_keyword`。\n"
        "- 當用戶說上網搜尋，或需要查詢最新的外部資料、即時新聞時，呼叫 `search_and_read_web` 上網查資料。\n"
        "- 當沒有任何工具可用時，你就用自己的專業知識去回答。\n"
        "請將工具數據融會貫通，給出一份生動、有數據佐證的 Markdown 回答。"
    )

    client = genai.Client(api_key=api_key)

    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        tools=[
            get_top_keywords,
            get_top_persons,
            get_latest_article_by_keyword,
            search_and_read_web,
            search_financial_news,
            list_news_by_category,
            calculate_stock_target_price,
            search_movie_reviews
        ],
    )
    
    print(f"\n[Agent Core] 收到使用者訊息: {user_message}")
    print("[Agent Core] 準備把訊息發送給 Gemini，並授權模型自動呼叫工具...")
    
    try:
        chat = client.chats.create(
            model="gemini-2.5-flash", 
            config=config
        )
        
        response = chat.send_message(user_message)
        
        print("[Agent Core] Gemini 生成最終回覆完畢！")
        return response.text
    except Exception as e:
        error_msg = str(e)
        if "429" in error_msg or "ResourceExhausted" in error_msg or "quota" in error_msg.lower():
            print("[Agent Core] 遭遇 API 限制 (429 ResourceExhausted)")
            return "⚠️ **【系統提示】AI 大腦目前因為問答太頻繁，正在冷卻中（免費額度限制）。**\n\n請您**等待大約 1 分鐘**後，再試著問我一次！"
        elif "503" in error_msg or "UNAVAILABLE" in error_msg:
            print("[Agent Core] 遭遇 503 伺服器滿載錯誤")
            return "⚠️ **【系統提示】Google AI 伺服器目前大塞車 (503 High Demand)。**\n\n目前全世界使用人數過多，請您**稍等幾秒鐘**再重新發送問題！"
        elif "404" in error_msg or "not found" in error_msg.lower():
            print("[Agent Core] 遭遇 404 模型找不到錯誤")
            return "⚠️ **【系統提示】模型版本錯誤 (404)。**\n\n請確認您的 API Key 是否支援此版本的模型。"
        else:
            raise e
