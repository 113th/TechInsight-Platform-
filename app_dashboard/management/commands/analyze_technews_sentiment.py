import json
import os
import re
from datetime import datetime

import requests
from django.core.management.base import BaseCommand
from django.utils import timezone

from app_dashboard.models import TechNewsArticle, TechNewsSentiment


def load_env_file():
    """
    簡單讀取 .env 檔案。
    會依序找：
    1. 目前執行 manage.py 的資料夾 .env
    2. 上一層資料夾 .env
    """
    possible_paths = [
        os.path.join(os.getcwd(), ".env"),
        os.path.join(os.path.dirname(os.getcwd()), ".env"),
    ]

    for path in possible_paths:
        if not os.path.exists(path):
            continue

        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()

                if not line or line.startswith("#") or "=" not in line:
                    continue

                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip())


class Command(BaseCommand):
    help = "使用 Gemini API 分析 TechNews 新聞情緒，並推估網友留言情緒"

    def add_arguments(self, parser):
        parser.add_argument(
            "--limit",
            type=int,
            default=20,
            help="一次最多分析幾篇，預設 20 篇",
        )

        parser.add_argument(
            "--keyword",
            type=str,
            default="",
            help="只分析包含指定關鍵字的文章，例如 台積電、輝達、AI",
        )

        parser.add_argument(
            "--reanalyze",
            action="store_true",
            help="是否重新分析已經分析過的文章",
        )

    def handle(self, *args, **options):
        load_env_file()

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            self.stdout.write(self.style.ERROR("找不到 GEMINI_API_KEY，請先在 .env 設定 API Key"))
            return

        limit = options["limit"]
        keyword = options["keyword"].strip()
        reanalyze = options["reanalyze"]

        articles = TechNewsArticle.objects.all().order_by("-date", "-id")

        if keyword:
            articles = articles.filter(title__icontains=keyword) | articles.filter(content__icontains=keyword)

        if not reanalyze:
            analyzed_ids = TechNewsSentiment.objects.filter(is_analyzed=True).values_list("article_id", flat=True)
            articles = articles.exclude(id__in=analyzed_ids)

        articles = articles[:limit]

        count = articles.count()

        if count == 0:
            self.stdout.write(self.style.WARNING("沒有需要分析的文章"))
            return

        self.stdout.write(self.style.WARNING(f"準備分析 {count} 篇文章..."))

        success_count = 0

        for article in articles:
            self.stdout.write("")
            self.stdout.write(f"分析：{article.title}")

            result = self.call_gemini(api_key, article)

            if not result:
                self.stdout.write(self.style.ERROR("AI 分析失敗，跳過"))
                continue

            sentiment, created = TechNewsSentiment.objects.update_or_create(
                article=article,
                defaults={
                    "positive_score": result.get("positive_score", 0),
                    "negative_score": result.get("negative_score", 0),
                    "neutral_score": result.get("neutral_score", 0),
                    "cheer_up": result.get("cheer_up", 0),
                    "happy": result.get("happy", 0),
                    "mixed": result.get("mixed", 0),
                    "dumbfounded": result.get("dumbfounded", 0),
                    "angry": result.get("angry", 0),
                    "sad": result.get("sad", 0),
                    "ai_summary": result.get("ai_summary", ""),
                    "is_analyzed": True,
                    "analyzed_at": timezone.now(),
                },
            )

            article.keywords = result.get("keywords", "")
            article.companies = result.get("companies", "")
            article.people = result.get("people", "")
            article.save()

            success_count += 1
            self.stdout.write(self.style.SUCCESS("完成"))

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"AI 分析完成，共完成 {success_count} 篇"))

    def call_gemini(self, api_key, article):
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            "gemini-2.0-flash-lite:generateContent"
            f"?key={api_key}"
        )

        content = article.content or article.summary or ""
        content = content[:3500]

        prompt = f"""
你是一位新聞輿情分析助理。請根據以下 TechNews 新聞內容，分析新聞情緒與可能的網友留言情緒。

請注意：
1. TechNews 沒有穩定可爬的真實留言區，所以留言情緒是根據新聞內容推估。
2. 所有分數請使用 0 到 100。
3. 新聞情緒 positive_score、negative_score、neutral_score 三者加總必須等於 100。
4. 網友留言情緒 cheer_up、happy、mixed、dumbfounded、angry、sad 六者加總必須等於 100。
5. 請抽出新聞中的公司名稱、人名、關鍵字，方便網站搜尋。
6. 只回傳 JSON，不要加 Markdown，不要加解釋文字。

新聞分類：{article.category}
新聞日期：{article.date}
新聞標題：{article.title}
新聞內容：
{content}

請回傳 JSON 格式如下：
{{
  "positive_score": 0,
  "negative_score": 0,
  "neutral_score": 100,
  "cheer_up": 0,
  "happy": 0,
  "mixed": 100,
  "dumbfounded": 0,
  "angry": 0,
  "sad": 0,
  "keywords": "AI, 半導體, 台積電",
  "companies": "台積電, NVIDIA",
  "people": "黃仁勳",
  "ai_summary": "用 80 字以內說明這篇新聞可能引起的網友反應"
}}
"""

        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": prompt
                        }
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.2,
                "maxOutputTokens": 1024
            }
        }

        try:
            response = requests.post(url, json=payload, timeout=45)

            if response.status_code != 200:
                self.stdout.write(self.style.ERROR(f"Gemini API 錯誤：HTTP {response.status_code}"))
                self.stdout.write(self.style.WARNING("Google API 目前無法使用，改用本機備援分析。"))
                return self.fallback_analysis(article)

            data = response.json()

            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return self.parse_json(text)

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Gemini API 錯誤：{type(e).__name__}"))
            return None
        
    def parse_json(self, text):
        text = text.strip()

        text = text.replace("```json", "")
        text = text.replace("```", "")
        text = text.strip()

        match = re.search(r"\{.*\}", text, re.S)

        if not match:
            return None

        json_text = match.group(0)

        try:
            result = json.loads(json_text)
        except Exception:
            return None

        return self.normalize_scores(result)

    def fallback_analysis(self, article):
            
        """
        Gemini API 額度不足時使用的本機備援分析。
        目的：讓作業頁面可以先產生資料並完成展示。
        之後 API 額度恢復，可以用 --reanalyze 重新分析。
        """

        text = f"{article.title} {article.content or ''}"

        positive_words = [
            "成長", "突破", "成功", "創新", "增加", "提升", "獲利",
            "亮眼", "復甦", "合作", "擴大", "領先", "升級", "改善",
            "推出", "投資", "需求", "熱門"
        ]

        negative_words = [
            "下滑", "衰退", "裁員", "虧損", "風險", "危機", "失敗",
            "延遲", "限制", "制裁", "警告", "攻擊", "不利", "壓力",
            "疑慮", "跌", "減少"
        ]

        mixed_words = [
            "可能", "預估", "觀望", "挑戰", "影響", "變數", "競爭",
            "不確定", "市場", "供應鏈", "成本", "政策"
        ]

        positive_count = sum(1 for word in positive_words if word in text)
        negative_count = sum(1 for word in negative_words if word in text)
        mixed_count = sum(1 for word in mixed_words if word in text)

        total = positive_count + negative_count + mixed_count

        if total == 0:
            positive_score = 30
            negative_score = 20
            neutral_score = 50
        else:
            positive_score = round((positive_count / total) * 100, 1)
            negative_score = round((negative_count / total) * 100, 1)
            neutral_score = round(100 - positive_score - negative_score, 1)

            if neutral_score < 0:
                neutral_score = 0

        cheer_up = round(positive_score * 0.35, 1)
        happy = round(positive_score * 0.45, 1)
        angry = round(negative_score * 0.4, 1)
        sad = round(negative_score * 0.3, 1)
        dumbfounded = round(negative_score * 0.3, 1)
        mixed = round(100 - cheer_up - happy - angry - sad - dumbfounded, 1)

        if mixed < 0:
            mixed = 0

        keywords = self.extract_keywords(text)

        return {
            "positive_score": positive_score,
            "negative_score": negative_score,
            "neutral_score": neutral_score,
            "cheer_up": cheer_up,
            "happy": happy,
            "mixed": mixed,
            "dumbfounded": dumbfounded,
            "angry": angry,
            "sad": sad,
            "keywords": ", ".join(keywords),
            "companies": self.extract_companies(text),
            "people": "",
            "ai_summary": "因 Gemini API 額度限制，暫使用本機備援規則推估新聞情緒與網民可能反應。"
        }

    def extract_keywords(self, text):
        candidate_keywords = [
            "AI", "人工智慧", "半導體", "晶片", "台積電", "NVIDIA", "輝達",
            "蘋果", "Apple", "Google", "Meta", "OpenAI", "SpaceX",
            "電動車", "機器人", "無人機", "智慧手機", "記憶體",
            "伺服器", "資料中心", "財報", "出口", "供應鏈",
            "先進製程", "晶圓", "面板", "電池", "太空", "國防"
        ]

        found = []

        for keyword in candidate_keywords:
            if keyword in text and keyword not in found:
                found.append(keyword)

        return found[:10]

    def extract_companies(self, text):
        company_list = [
            "台積電", "聯發科", "鴻海", "廣達", "緯創", "和碩",
            "NVIDIA", "輝達", "Apple", "蘋果", "Google", "Meta",
            "OpenAI", "Microsoft", "微軟", "SpaceX", "Tesla", "特斯拉",
            "ASML", "三星", "Intel", "英特爾", "AMD", "工研院", "中科院"
        ]

        found = []

        for company in company_list:
            if company in text and company not in found:
                found.append(company)

        return ", ".join(found)

    def normalize_scores(self, result):
        """
        防止 AI 回傳分數不是數字。
        """
        number_fields = [
            "positive_score",
            "negative_score",
            "neutral_score",
            "cheer_up",
            "happy",
            "mixed",
            "dumbfounded",
            "angry",
            "sad",
        ]

        for field in number_fields:
            try:
                result[field] = float(result.get(field, 0))
            except Exception:
                result[field] = 0

        text_fields = [
            "keywords",
            "companies",
            "people",
            "ai_summary",
        ]

        for field in text_fields:
            value = result.get(field, "")
            if isinstance(value, list):
                value = ", ".join(value)
            result[field] = str(value)

        return result