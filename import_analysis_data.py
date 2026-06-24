import os
from collections import Counter, defaultdict
from itertools import combinations

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mysite.settings")

import django
django.setup()

from app_dashboard.models import (
    NewsData,
    KeywordRank,
    PersonRank,
    KeywordRelation,
    CompanyAnalysis,
    SentimentAnalysis,
)


# 清空舊的分析資料，避免重複匯入
KeywordRank.objects.all().delete()
PersonRank.objects.all().delete()
KeywordRelation.objects.all().delete()
CompanyAnalysis.objects.all().delete()
SentimentAnalysis.objects.all().delete()

articles = NewsData.objects.all()

print("原始新聞資料筆數：", articles.count())


# =========================
# 1. 熱門關鍵詞排行 KeywordRank
# =========================

stopwords = {
    "的", "了", "在", "是", "和", "與", "及", "也", "就", "都", "而", "或",
    "為", "以", "對", "將", "中", "上", "下", "到", "從", "等", "被", "讓",
    "公司", "表示", "指出", "市場", "產品", "技術", "相關", "目前", "今年"
}

keyword_counter = Counter()
keyword_article_counter = Counter()
category_keyword_counter = defaultdict(Counter)
category_keyword_article_counter = defaultdict(Counter)

for article in articles:
    tokens = article.tokens_v2.split() if article.tokens_v2 else []
    clean_tokens = []

    for token in tokens:
        token = token.strip()
        if len(token) >= 2 and token not in stopwords:
            clean_tokens.append(token)

    keyword_counter.update(clean_tokens)

    unique_tokens = set(clean_tokens)
    keyword_article_counter.update(unique_tokens)

    category_keyword_counter[article.category].update(clean_tokens)
    category_keyword_article_counter[article.category].update(unique_tokens)

# 整體熱門關鍵詞 Top 100
for keyword, count in keyword_counter.most_common(100):
    KeywordRank.objects.create(
        keyword=keyword,
        category="全部",
        count=count,
        article_count=keyword_article_counter[keyword],
    )

# 各分類熱門關鍵詞 Top 30
for category, counter in category_keyword_counter.items():
    for keyword, count in counter.most_common(30):
        KeywordRank.objects.create(
            keyword=keyword,
            category=category,
            count=count,
            article_count=category_keyword_article_counter[category][keyword],
        )

print("KeywordRank 匯入完成")


# =========================
# 2. 熱門人物排行 PersonRank
# =========================

person_list = [
    "黃仁勳", "馬斯克", "蘇姿丰", "庫克", "郭台銘", "張忠謀", "魏哲家",
    "Jensen Huang", "Elon Musk", "Lisa Su", "Tim Cook",
]

person_counter = Counter()
person_article_counter = Counter()

for article in articles:
    text = f"{article.title} {article.content}"

    for person in person_list:
        count = text.count(person)
        if count > 0:
            person_counter[person] += count
            person_article_counter[person] += 1

for person, count in person_counter.most_common():
    PersonRank.objects.create(
        person_name=person,
        category="全部",
        count=count,
        article_count=person_article_counter[person],
    )

print("PersonRank 匯入完成")


# =========================
# 3. 公司分析 CompanyAnalysis
# =========================

company_list = [
    "台積電", "TSMC", "輝達", "NVIDIA", "Google", "Meta", "SpaceX",
    "OpenAI", "Anthropic", "ASML", "聯發科", "鴻海", "Sony",
    "YouTube", "TrendForce", "Marvell", "GoPro", "Globalstar", "Credo",
]

company_counter = Counter()
company_article_counter = Counter()

for article in articles:
    text = f"{article.title} {article.content}"

    for company in company_list:
        count = text.count(company)
        if count > 0:
            company_counter[company] += count
            company_article_counter[company] += 1

for company, count in company_counter.most_common():
    CompanyAnalysis.objects.create(
        company_name=company,
        category="全部",
        mention_count=count,
        article_count=company_article_counter[company],
    )

print("CompanyAnalysis 匯入完成")


# =========================
# 4. 關鍵詞關聯 KeywordRelation
# =========================

top_keywords = [keyword for keyword, count in keyword_counter.most_common(30)]
relation_counter = Counter()

for article in articles:
    tokens = article.tokens_v2.split() if article.tokens_v2 else []
    unique_tokens = set(tokens)

    appeared_keywords = []

    for keyword in top_keywords:
        if keyword in unique_tokens or keyword in article.content:
            appeared_keywords.append(keyword)

    for source, target in combinations(sorted(set(appeared_keywords)), 2):
        relation_counter[(source, target)] += 1

for (source, target), count in relation_counter.most_common(100):
    KeywordRelation.objects.create(
        source_keyword=source,
        target_keyword=target,
        relation_count=count,
        category="全部",
    )

print("KeywordRelation 匯入完成")


# =========================
# 5. 關鍵詞情緒分析 SentimentAnalysis
# =========================

positive_words = [
    "成長", "上升", "創新", "突破", "增加", "強勁", "看好", "成功",
    "擴大", "領先", "復甦", "改善", "優勢"
]

negative_words = [
    "下滑", "下降", "虧損", "衰退", "風險", "壓力", "失敗", "裁員",
    "減少", "疲弱", "延遲", "短缺", "危機"
]

sentiment_keywords = [
    "AI", "台積電", "半導體", "輝達", "Google", "聯發科", "鴻海"
]

for keyword in sentiment_keywords:
    positive_count = 0
    negative_count = 0
    neutral_count = 0
    total_count = 0

    for article in articles:
        text = f"{article.title} {article.content}"

        if keyword not in text:
            continue

        total_count += 1

        pos_score = sum(text.count(word) for word in positive_words)
        neg_score = sum(text.count(word) for word in negative_words)

        if pos_score > neg_score:
            positive_count += 1
        elif neg_score > pos_score:
            negative_count += 1
        else:
            neutral_count += 1

    SentimentAnalysis.objects.create(
        keyword=keyword,
        positive_count=positive_count,
        negative_count=negative_count,
        neutral_count=neutral_count,
        total_count=total_count,
    )

print("SentimentAnalysis 匯入完成")

print("全部分析資料匯入完成")