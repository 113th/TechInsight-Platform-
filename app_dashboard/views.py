from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import pandas as pd
import re
from collections import Counter
import math
import ast
from datetime import datetime, timedelta
import os
from django.conf import settings
from .models import (
    NewsData,
    KeywordRank,
    PersonRank,
    KeywordRelation,
    CompanyAnalysis,
    SentimentAnalysis,
    TechNewsArticle,
    TechNewsSentiment,
    CrawlLog,
    MovieReview,
)
import json
import requests
import numpy as np
from django.db.models import Q

def welcome(request):
    return render(request, 'app_dashboard/welcome.html')



def top_keyword(request):
    df = pd.read_csv('app_dashboard/dataset/technews_14days.csv', sep='|')

    category = request.GET.get('category', '全部')
    top_n = request.GET.get('top_n', '10')

    try:
        top_n = int(top_n)
    except:
        top_n = 10

    if category != '全部':
        df = df[df['category'] == category]

    all_tokens = []

    for tokens in df['tokens_v2']:
        if pd.isna(tokens):
            continue
        words = tokens.split()
        all_tokens.extend(words)

    all_tokens = [w for w in all_tokens if len(w) > 1]

    counter = Counter(all_tokens)
    top_keywords = counter.most_common(top_n)

    categories = ['全部', '半導體', '網路', '智慧手機', '零組件', '財經', '尖端科技']

    context = {
        'top_keywords': top_keywords,
        'categories': categories,
        'selected_category': category,
        'top_n': top_n,
    }

    return render(request, 'app_dashboard/top_keyword.html', context)

def top_person(request):
    df = pd.read_csv('app_dashboard/dataset/top_person.csv')

    category = request.GET.get('category', '全部')
    top_n = request.GET.get('top_n', '5')

    try:
        top_n = int(top_n)
    except:
        top_n = 5

    categories = ['全部', '半導體', '網路', '智慧手機', '零組件', '財經', '尖端科技']

    if category == '全部':
        all_people = []

        for _, row in df.iterrows():
            people_list = ast.literal_eval(row['top_keys'])
            all_people.extend(people_list)

        person_total = {}
        for name, count in all_people:
            person_total[name] = person_total.get(name, 0) + count

        top_persons = sorted(person_total.items(), key=lambda x: x[1], reverse=True)[:top_n]

    else:
        row = df[df['category'] == category]

        if len(row) > 0:
            people_list = ast.literal_eval(row.iloc[0]['top_keys'])
            top_persons = people_list[:top_n]
        else:
            top_persons = []

    context = {
        'top_persons': top_persons,
        'categories': categories,
        'selected_category': category,
        'top_n': top_n,
    }

    return render(request, 'app_dashboard/top_person.html', context)

def reload_df_data():
    global df_user_keyword
    df_user_keyword = pd.read_csv('app_dashboard/dataset/technews_14days.csv', sep='|')

reload_df_data()

def user_keyword(request):
    return render(request, 'app_dashboard/user_keyword.html')

@csrf_exempt
def api_get_top_userkey(request):
    userkey = request.POST['userkey']
    cate = request.POST['cate']
    cond = request.POST['cond']
    weeks = int(request.POST['weeks'])

    keywords = userkey.split()

    df_query = filter_dataFrame(keywords, cond, cate, weeks)

    if len(df_query) == 0:
        return JsonResponse({'error': 'No results found'})

    key_freq_cat, key_occurrence_cat = count_keyword(df_query, keywords)
    key_time_freq = get_keyword_time_based_freq(df_query)

    response = {
        'key_occurrence_cat': key_occurrence_cat,
        'key_freq_cat': key_freq_cat,
        'key_time_freq': key_time_freq,
    }

    return JsonResponse(response)

def filter_dataFrame(user_keywords, cond, cate, weeks):
    end_date = df_user_keyword['date'].max()

    start_date = (
        datetime.strptime(end_date, '%Y-%m-%d').date()
        - timedelta(weeks=weeks)
    ).strftime('%Y-%m-%d')

    period_condition = (
        (df_user_keyword['date'] >= start_date) &
        (df_user_keyword['date'] <= end_date)
    )

    if cate == "全部":
        condition = period_condition
    else:
        condition = period_condition & (df_user_keyword['category'] == cate)

    if cond == 'and':
        condition = condition & df_user_keyword['content'].fillna('').apply(
            lambda text: all((kw.lower() in text.lower()) for kw in user_keywords)
        )
    else:
        condition = condition & df_user_keyword['content'].fillna('').apply(
            lambda text: any((kw.lower() in text.lower()) for kw in user_keywords)
        )

    return df_user_keyword[condition]

def count_keyword(df_query, query_keywords):
    news_categories = ['半導體', '網路', '智慧手機', '零組件', '財經', '尖端科技', '全部']

    cate_occurrence = {c: 0 for c in news_categories}
    cate_freq = {c: 0 for c in news_categories}

    for _, row in df_query.iterrows():
        cate_occurrence[row['category']] += 1
        cate_occurrence['全部'] += 1

        freq = sum([
            len(re.findall(keyword, row['content'], re.I))
            for keyword in query_keywords
        ])

        cate_freq[row['category']] += freq
        cate_freq['全部'] += freq

    return cate_freq, cate_occurrence

def get_keyword_time_based_freq(df_query):
    date_samples = df_query['date']

    query_freq = pd.DataFrame({
        'date_index': pd.to_datetime(date_samples),
        'freq': [1 for _ in range(len(df_query))]
    })

    data = query_freq.groupby(
        pd.Grouper(key='date_index', freq='D')
    ).sum()

    time_data = []

    for i, idx in enumerate(data.index):
        row = {
            'x': idx.strftime('%Y-%m-%d'),
            'y': int(data.iloc[i].freq)
        }
        time_data.append(row)

    return time_data

def keyword_relation(request):
    return render(request, 'app_dashboard/keyword_relation.html')

@csrf_exempt
def api_get_userkey_associate(request):
    userkey = request.POST.get('userkey')
    cate = request.POST.get('cate')
    cond = request.POST.get('cond')
    weeks = int(request.POST.get('weeks'))

    keywords = userkey.split()

    df_query = filter_dataFrame_fullText(keywords, cond, cate, weeks)

    if len(df_query) == 0:
        return JsonResponse({'error': 'No results found for the given keywords.'})

    newslinks = get_title_link_topk(df_query, k=10)
    related_words, clouddata = get_related_word_clouddata(df_query, keywords)
    same_paragraph = get_same_para(df_query, keywords, cond, k=10)

    response = {
        'newslinks': newslinks,
        'related_words': related_words,
        'same_paragraph': same_paragraph,
        'clouddata': clouddata,
        'num_articles': len(df_query),
    }

    return JsonResponse(response)

def keyword_in_text(keyword, text):
    if pd.isna(text):
        return False

    text = str(text)
    keyword = str(keyword).strip()

    # 純英文 / 數字關鍵字：要求前後都不能接英數字
    if re.fullmatch(r'[A-Za-z0-9_]+', keyword):
        pattern = r'(?<![A-Za-z0-9])' + re.escape(keyword) + r'(?![A-Za-z0-9])'
        return re.search(pattern, text, re.I) is not None

    # 中文或其他情況：維持包含判斷
    return keyword.lower() in text.lower()

def filter_dataFrame_fullText(user_keywords, cond, cate, weeks):
    end_date = df_user_keyword['date'].max()

    start_date = (
        datetime.strptime(end_date, '%Y-%m-%d').date()
        - timedelta(weeks=weeks)
    ).strftime('%Y-%m-%d')

    period_condition = (
        (df_user_keyword['date'] >= start_date) &
        (df_user_keyword['date'] <= end_date)
    )

    if cate == "全部":
        condition = period_condition
    else:
        condition = period_condition & (df_user_keyword['category'] == cate)

    if cond == 'and':
        condition = condition & df_user_keyword['content'].fillna('').apply(
            lambda text: all(keyword_in_text(qk, text) for qk in user_keywords)
        )
    else:
        condition = condition & df_user_keyword['content'].fillna('').apply(
            lambda text: any(keyword_in_text(qk, text) for qk in user_keywords)
        )

    return df_user_keyword[condition]


def get_title_link_topk(df_query, k=10):
    items = []

    for i in range(min(len(df_query), k)):
        category = df_query.iloc[i]['category']
        title = df_query.iloc[i]['title']
        link = df_query.iloc[i]['link']

        item_info = {
            'category': category,
            'title': title,
            'link': link,
        }

        items.append(item_info)

    return items


def get_related_word_clouddata(df_query, user_keywords):
    counter = Counter()

    for _, row in df_query.iterrows():
        tokens = str(row['tokens_v2']).split()
        tokens = [t for t in tokens if len(t) > 1]

        # 排除使用者自己輸入的關鍵字
        tokens = [t for t in tokens if t.lower() not in [kw.lower() for kw in user_keywords]]

        counter.update(tokens)

    wf_pairs = counter.most_common(20)

    if not wf_pairs:
        return [], []

    min_ = wf_pairs[-1][1]
    max_ = wf_pairs[0][1]

    textSizeMin = 20
    textSizeMax = 100

    if max_ == min_:
        clouddata = [{'text': w, 'size': 40} for w, f in wf_pairs]
    else:
        clouddata = [
            {
                'text': w,
                'size': int(textSizeMin + (f - min_) / (max_ - min_) * (textSizeMax - textSizeMin))
            }
            for w, f in wf_pairs
        ]

    related_words = [f"{w},{f}" for w, f in wf_pairs]

    return related_words, clouddata


def cut_paragraph(text):
    paragraphs = text.split('。')
    paragraphs = list(filter(None, paragraphs))
    return paragraphs


def get_same_para(df_query, user_keywords, cond, k=10):
    same_para = []

    for text in df_query['content'].fillna(''):
        paragraphs = cut_paragraph(text)

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            para += "。"

            if cond == 'and':
                if all([keyword_in_text(kw, para) for kw in user_keywords]):
                    same_para.append(para)
            else:
                if any([keyword_in_text(kw, para) for kw in user_keywords]):
                    same_para.append(para)

    return same_para[:k]

def midterm_analysis(request):
    import pandas as pd
    import re
    import json

    df_stats = pd.read_csv('app_dashboard/dataset/company_stats.csv')
    df_news = pd.read_csv('app_dashboard/dataset/technews_14days.csv', sep='|')

    company_input = request.GET.get('company', '台積電 NVIDIA Google').strip()
    companies = [c.strip() for c in company_input.split() if c.strip()]

    categories = ['半導體', '網路', '智慧手機', '零組件', '財經', '尖端科技']
    all_dates = sorted(df_news['date'].dropna().unique().tolist())

    company_summaries = []
    category_series = []
    time_series = []

    for company in companies:
        total_articles = 0
        total_mentions = 0

        category_counts = {c: 0 for c in categories}
        date_counts = {d: 0 for d in all_dates}

        for _, row in df_news.iterrows():
            text = str(row['content'])
            # 清理固定尾巴內容，跟 build_company_stats.py 一致
            text = re.sub(r'從這裡可透過《Google 新聞》追蹤 TechNews.*', '', text)
            text = re.sub(r'（首圖來源.*?）', '', text)
            text = re.sub(r'TechNews 科技新報.*?分享的貼文', '', text)
            cate = row['category']
            date_str = row['date']

            if re.fullmatch(r'[A-Za-z0-9_]+', company):
                pattern = r'(?<![A-Za-z0-9])' + re.escape(company) + r'(?![A-Za-z0-9])'
                matches = re.findall(pattern, text, re.I)
            else:
                matches = re.findall(re.escape(company), text)

            if matches:
                match_count = len(matches)
                total_articles += 1
                total_mentions += match_count

                if cate in category_counts:
                    category_counts[cate] += match_count

                if date_str in date_counts:
                    date_counts[date_str] += match_count

        company_summaries.append({
            'company': company,
            'articles': total_articles,
            'mentions': total_mentions,
        })

        category_series.append({
            'label': company,
            'data': [category_counts[c] for c in categories]
        })

        time_series.append({
            'label': company,
            'data': [date_counts[d] for d in all_dates]
        })

    top_n = request.GET.get('top_n', '10')
    top_n = int(top_n)
    top_companies = df_stats.head(top_n)

    context = {
        'company': company_input,
        'company_summaries': company_summaries,
        'top_companies': top_companies.to_dict(orient='records'),
        'top_n': top_n,

        'category_labels_json': json.dumps(categories, ensure_ascii=False),
        'category_series_json': json.dumps(category_series, ensure_ascii=False),

        'time_labels_json': json.dumps(all_dates, ensure_ascii=False),
        'time_series_json': json.dumps(time_series, ensure_ascii=False),
    }

    return render(request, 'app_dashboard/midterm_analysis.html', context)

def company_analysis(request):
    import pandas as pd
    df = pd.read_csv('app_dashboard/dataset/company_stats.csv')

    # 只取前10名
    top10 = df.head(10)

    return render(request, 'app_dashboard/company_analysis.html', {
        'top10': top10.to_dict(orient='records')
    })

def simple_sentiment(text):
    """
    簡單版情緒判斷：
    用關鍵詞判斷正面、負面、中立。
    這不是 AI 模型，但可以先做出網站功能。
    """
    text = str(text)

    positive_words = [
        "成長", "上升", "增加", "創新高", "成功", "看好", "獲利", "強勁",
        "突破", "擴大", "受惠", "回升", "優於", "成效", "升級","大增",
        "新高", "利多", "熱銷", "擴產", "優勢"

    ]

    negative_words = [
        "下滑", "下降", "減少", "虧損", "裁員", "衰退", "風險", "危機",
        "下跌", "疲弱", "不如預期", "受挫", "損失", "警告", "放緩",
        "重挫", "利空", "壓力", "挑戰"
    ]

    pos_count = sum(word in text for word in positive_words)
    neg_count = sum(word in text for word in negative_words)

    if pos_count > neg_count:
        return "正面"
    elif neg_count > pos_count:
        return "負面"
    else:
        return "中立"

def user_keyword_sentiment(request):
    csv_path = os.path.join(
        settings.BASE_DIR,
        "app_dashboard",
        "dataset",
        "April_technews.csv"
    )

    df = pd.read_csv(csv_path, sep="|")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    # ===== 取得查詢條件 =====
    keyword = request.GET.get("keyword", "").strip()
    cond = request.GET.get("cond", "and")   # and / or
    category = request.GET.get("category", "全部")
    weeks = int(request.GET.get("weeks", 2))   # 最近幾週

    result_df = df.copy()

    # ===== 類別篩選 =====
    if category != "全部":
        result_df = result_df[result_df["category"] == category]

    # ===== 時間篩選（最近幾週）=====
    if not result_df.empty:
        max_date = result_df["date"].max()
        start_date = max_date - pd.Timedelta(weeks=weeks)
        result_df = result_df[result_df["date"] >= start_date]

    # ===== 關鍵字搜尋（支援 AND / OR）=====
    if keyword:
        keywords = keyword.split()   # 用空白切多個關鍵字
        combined_text = (
            result_df["title"].astype(str) + " " + result_df["content"].astype(str)
        )

        if cond == "and":
            mask = combined_text.apply(
                lambda text: all(k.lower() in text.lower() for k in keywords)
            )
        else:  # or
            mask = combined_text.apply(
                lambda text: any(k.lower() in text.lower() for k in keywords)
            )

        result_df = result_df[mask]

    # ===== 情緒分析 =====
    if not result_df.empty:
        result_df["sentiment"] = (
            result_df["title"].astype(str) + " " + result_df["content"].astype(str)
        ).apply(simple_sentiment)
    else:
        result_df["sentiment"] = []

    # ===== 統計情緒篇數 =====
    positive_count = int((result_df["sentiment"] == "正面").sum()) if not result_df.empty else 0
    negative_count = int((result_df["sentiment"] == "負面").sum()) if not result_df.empty else 0
    neutral_count = int((result_df["sentiment"] == "中立").sum()) if not result_df.empty else 0

    sentiment_counts = {
        "正面": positive_count,
        "負面": negative_count,
        "中立": neutral_count,
    }

    # ===== 每日情緒趨勢 =====
    if not result_df.empty:
        daily_sentiment = (
            result_df.groupby([result_df["date"].dt.strftime("%Y-%m-%d"), "sentiment"])
            .size()
            .unstack(fill_value=0)
            .reset_index()
            .rename(columns={"date": "day"})
        )

        daily_data = daily_sentiment.to_dict(orient="records")
    else:
        daily_data = []

    # 類別選單
    categories = ["全部"] + sorted(df["category"].dropna().unique().tolist())

    # 顯示文章
    articles = (
        result_df.sort_values("date", ascending=False)
        .head(50)
        .to_dict(orient="records")
    )

    context = {
        "keyword": keyword,
        "cond": cond,
        "category": category,
        "weeks": weeks,
        "week_options": [1, 2, 3, 4, 6, 8, 12],
        "categories": categories,
        "sentiment_counts": sentiment_counts,
        "daily_data": daily_data,
        "articles": articles,
        "total_count": len(result_df),
        "positive_count": positive_count,
        "negative_count": negative_count,
        "neutral_count": neutral_count,
    }

    return render(request, "app_dashboard/user_keyword_sentiment.html", context)

def company_pk(request):
    csv_path = os.path.join(
        settings.BASE_DIR,
        "app_dashboard",
        "dataset",
        "April_technews.csv"
    )

    df = pd.read_csv(csv_path, sep="|")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    company_image_map = {
        "台積電": "tsmc.png",
        "TSMC": "tsmc.png",
        "輝達": "nvidia.png",
        "NVIDIA": "nvidia.png",
        "Google": "google.png",
        "Meta": "meta.png",
        "SpaceX": "spacex.png",
        "Anthropic": "anthropic.png",
        "ASML": "asml.png",
        "TrendForce": "trendforce.png",
        "YouTube": "youtube.png",
        "盛美半導體": "acm_research.png",
        "ACM Research": "acm_research.png",
        "Marvell": "marvell.png",
        "GoPro": "gopro.png",
        "Sony": "sony.png",
        "Globalstar": "globalstar.png",
        "Credo": "credo.png",
        "OpenAI": "openai.png",
        "TechNews": "technews.png",
        "聯發科": "MediaTek.png",
        "鴻海": "Foxconn.png",
    }

    # 使用者輸入公司名稱，空白或逗號都可以
    companies_text = request.GET.get("companies", "台積電 聯發科 鴻海 輝達").strip()

    # 支援：台積電 聯發科 鴻海
    # 也支援：台積電,聯發科,鴻海
    companies_text = companies_text.replace(",", " ")
    companies = [c.strip() for c in companies_text.split() if c.strip()]

    company_results = []

    for company in companies:
        combined_text = df["title"].astype(str) + " " + df["content"].astype(str)

        mask = combined_text.str.contains(company, na=False)
        company_df = df[mask].copy()

        article_count = len(company_df)

        if article_count > 0:
            # 出現次數：標題 + 內文中出現幾次
            title_mentions = company_df["title"].astype(str).str.count(company).sum()
            content_mentions = company_df["content"].astype(str).str.count(company).sum()
            total_mentions = int(title_mentions + content_mentions)

            # 情緒分析
            company_df["sentiment"] = (
                company_df["title"].astype(str) + " " + company_df["content"].astype(str)
            ).apply(simple_sentiment)

            positive_count = int((company_df["sentiment"] == "正面").sum())
            neutral_count = int((company_df["sentiment"] == "中立").sum())
            negative_count = int((company_df["sentiment"] == "負面").sum())

            positive_pct = round(positive_count / article_count * 100)
            neutral_pct = round(neutral_count / article_count * 100)
            negative_pct = round(negative_count / article_count * 100)

        else:
            total_mentions = 0
            positive_count = 0
            neutral_count = 0
            negative_count = 0
            positive_pct = 0
            neutral_pct = 0
            negative_pct = 0

        image_filename = company_image_map.get(company, "")

        if image_filename:
            image_url = f"/static/app_dashboard/company_images/{image_filename}"
        else:
            image_url = ""

        company_results.append({
            "name": company,
            "article_count": int(article_count),
            "total_mentions": int(total_mentions),

            "positive_count": positive_count,
            "neutral_count": neutral_count,
            "negative_count": negative_count,

            "positive_pct": positive_pct,
            "neutral_pct": neutral_pct,
            "negative_pct": negative_pct,

            "image_url": image_url,
        })

    # 依總聲量排序
    company_results = sorted(
        company_results,
        key=lambda x: x["total_mentions"],
        reverse=True
    )

    # 類別聲量資料
    categories = sorted(df["category"].dropna().unique().tolist())
    category_chart_data = []

    for category in categories:
        row = {"category": category}
        category_df = df[df["category"] == category]
        category_text = category_df["title"].astype(str) + " " + category_df["content"].astype(str)

        for company in companies:
            row[company] = int(category_text.str.contains(company, na=False).sum())

        category_chart_data.append(row)

    context = {
        "companies_text": companies_text,
        "companies": companies,
        "company_results": company_results,
        "categories": categories,
        "category_chart_data": category_chart_data,
    }

    return render(request, "app_dashboard/company_pk.html", context)

def userkeyword_db(request):
    return render(request, "app_dashboard/userkeyword_db.html")


def api_get_userkey_data(request):
    keyword = request.GET.get("keyword", "").strip()

    if keyword == "":
        return JsonResponse({
            "keyword": keyword,
            "count": 0,
            "category_count": {},
            "latest_date": None,
            "articles": []
        })

    articles = NewsData.objects.filter(
        content__icontains=keyword
    ).order_by("-date")[:15]

    #articles = all_articles[:50]

    data = []

    for article in articles:
        data.append({
            "item_id": article.item_id,
            "date": article.date.strftime("%Y-%m-%d"),
            "category": article.category,
            "title": article.title,
            "content": article.content[:150],
            "link": article.link,
        })

    category_count = {}

    for article in all_articles:
        category = article.category

        if category not in category_count:
            category_count[category] = 0

        category_count[category] += 1

    latest_article = all_articles.first()

    latest_date = None
    if latest_article:
        latest_date = latest_article.date.strftime("%Y-%m-%d")

    return JsonResponse({
        "keyword": keyword,
        "count": all_articles.count(),
        "category_count": category_count,
        "latest_date": latest_date,
        "articles": data
    })

def db_keyword_rank(request):
    keyword_ranks = KeywordRank.objects.all().order_by("-count")[:100]

    return render(request, "app_dashboard/db_keyword_rank.html", {
        "keyword_ranks": keyword_ranks
    })

def db_person_rank(request):
    person_ranks = PersonRank.objects.all().order_by("-count")

    return render(request, "app_dashboard/db_person_rank.html", {
        "person_ranks": person_ranks
    })


def db_keyword_relation(request):
    keyword_relations = KeywordRelation.objects.all().order_by("-relation_count")[:100]

    return render(request, "app_dashboard/db_keyword_relation.html", {
        "keyword_relations": keyword_relations
    })


def db_company_analysis(request):
    company_analysis = CompanyAnalysis.objects.all().order_by("-mention_count")

    return render(request, "app_dashboard/db_company_analysis.html", {
        "company_analysis": company_analysis
    })


def db_sentiment_analysis(request):
    sentiment_analysis = SentimentAnalysis.objects.all().order_by("-total_count")

    return render(request, "app_dashboard/db_sentiment_analysis.html", {
        "sentiment_analysis": sentiment_analysis
    })


# =========================
# w12-5 AI 生成分析報告
# =========================

def llm_report(request):
    return render(request, "app_dashboard/llm_report.html")


@csrf_exempt
def api_get_llm_report(request):
    keyword = request.POST.get("keyword", "").strip()

    if keyword == "":
        return JsonResponse({
            "error": "請輸入關鍵字"
        })

    articles = NewsData.objects.filter(
        content__icontains=keyword
    ).order_by("-date")[:30]

    if not articles:
        return JsonResponse({
            "error": "找不到相關新聞資料"
        })

    category_count = {
        "半導體": 0,
        "網路": 0,
        "智慧手機": 0,
        "零組件": 0,
        "財經": 0,
        "尖端科技": 0,
    }

    sentiment_count = {
        "正面": 0,
        "負面": 0,
        "中立": 0,
    }

    time_count = {}

    article_list = []

    for article in articles:
        if article.category in category_count:
            category_count[article.category] += 1
        else:
            category_count[article.category] = 1

        date_str = article.date.strftime("%Y-%m-%d")
        time_count[date_str] = time_count.get(date_str, 0) + 1

        text = f"{article.title} {article.content}"
        sentiment = simple_sentiment(text)
        sentiment_count[sentiment] += 1

        article_list.append({
            "date": article.date.strftime("%Y-%m-%d"),
            "category": article.category,
            "title": article.title,
            "content": article.content[:200],
            "link": article.link,
        })

    prompt = f"""
你是一位科技新聞資料分析師，請根據以下資料產生一份中文分析報告。

分析關鍵字：{keyword}

一、新聞分類統計：
{json.dumps(category_count, ensure_ascii=False)}

二、情緒分析統計：
{json.dumps(sentiment_count, ensure_ascii=False)}

三、新聞摘要資料：
{json.dumps(article_list[:6], ensure_ascii=False)}

請用以下格式輸出：
1. 關鍵字整體聲量分析
2. 主要出現在哪些新聞分類
3. 情緒分析結果
4. 可能原因分析
5. 結論與建議

請用學生報告風格撰寫，內容清楚、不要太短。
"""

    api_key = getattr(settings, "GEMINI_API_KEY", "")

    if not api_key:
        return JsonResponse({
            "error": "尚未設定 GEMINI_API_KEY，請先到 settings.py 設定 API Key"
        })

    #url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.1-flash-lite-preview:generateContent?key={api_key}"

    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text": prompt
                    }
                ]
            }
        ]
    }

    try:
        models = [
            "gemini-3.1-flash-lite-preview",
            "gemini-3-flash-preview",
            "gemini-2.5-flash",
            "gemini-2.5-flash-lite",
        ]

        last_error_message = ""

        for model_name in models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"

            try:
                response = requests.post(url, json=payload, timeout=90)
                result = response.json()

                print("Gemini model =", model_name)
                print("Gemini response =", result)

                if "error" in result:
                    last_error_message = result["error"].get("message", "未知錯誤")
                    continue

                if "candidates" in result:
                    report = result["candidates"][0]["content"]["parts"][0]["text"]

                    return JsonResponse({
                        "keyword": keyword,
                        "category_count": category_count,
                        "sentiment_count": sentiment_count,
                        "time_count": time_count,
                        "articles": article_list,
                        "report": report,
                        "used_model": model_name,
                    })

            except Exception as e:
                last_error_message = str(e)
                continue

        return JsonResponse({
            "error": f"所有 Gemini 模型都暫時無法使用，最後錯誤：{last_error_message}"
        })

        return JsonResponse({
            "keyword": keyword,
            "category_count": category_count,
            "sentiment_count": sentiment_count,
            "time_count": time_count,
            "articles": article_list,
            "report": report,
        })

    except Exception as e:
        return JsonResponse({
            "error": f"AI 報告產生失敗：{str(e)}"
        })


# =========================
# w12-6 Correlation analysis
# =========================

def correlation_analysis(request):
    return render(request, "app_dashboard/correlation_analysis.html")


@csrf_exempt
def api_get_correlation_analysis(request):
    keyword1 = request.POST.get("keyword1", "").strip()
    keyword2 = request.POST.get("keyword2", "").strip()

    if keyword1 == "" or keyword2 == "":
        return JsonResponse({
            "error": "請輸入兩組關鍵字"
        })

    csv_path = os.path.join(
        settings.BASE_DIR,
        "app_dashboard",
        "dataset",
        "April_technews.csv"
    )

    df = pd.read_csv(csv_path, sep="|")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])

    df["date_str"] = df["date"].dt.strftime("%Y-%m-%d")

    all_dates = sorted(df["date_str"].unique().tolist())

    keyword1_counts = []
    keyword2_counts = []

    for day in all_dates:
        day_df = df[df["date_str"] == day]
        combined_text = day_df["title"].astype(str) + " " + day_df["content"].astype(str)

        count1 = combined_text.str.contains(keyword1, case=False, na=False).sum()
        count2 = combined_text.str.contains(keyword2, case=False, na=False).sum()

        keyword1_counts.append(int(count1))
        keyword2_counts.append(int(count2))

    if sum(keyword1_counts) == 0 or sum(keyword2_counts) == 0:
        return JsonResponse({
            "error": "其中一個關鍵字沒有找到資料，請換其他關鍵字"
        })

    if len(set(keyword1_counts)) == 1 or len(set(keyword2_counts)) == 1:
        pearson_coef = 0
        p_value = None
    else:
        try:
            from scipy.stats import pearsonr
            pearson_coef, p_value = pearsonr(keyword1_counts, keyword2_counts)
            pearson_coef = round(float(pearson_coef), 4)
            p_value = round(float(p_value), 4)
        except:
            pearson_coef = round(float(np.corrcoef(keyword1_counts, keyword2_counts)[0, 1]), 4)
            p_value = None

    line_data = []

    for i, day in enumerate(all_dates):
        line_data.append({
            "date": day,
            keyword1: keyword1_counts[i],
            keyword2: keyword2_counts[i],
        })

    if pearson_coef >= 0.7:
        explanation = "高度正相關，代表兩組關鍵字的新聞聲量變化趨勢很相似。"
    elif pearson_coef >= 0.3:
        explanation = "中度正相關，代表兩組關鍵字有一定程度的相似趨勢。"
    elif pearson_coef > -0.3:
        explanation = "低度相關，代表兩組關鍵字的聲量變化關係不明顯。"
    elif pearson_coef > -0.7:
        explanation = "中度負相關，代表兩組關鍵字的聲量變化方向部分相反。"
    else:
        explanation = "高度負相關，代表兩組關鍵字的聲量變化趨勢明顯相反。"

    return JsonResponse({
        "keyword1": keyword1,
        "keyword2": keyword2,
        "dates": all_dates,
        "keyword1_counts": keyword1_counts,
        "keyword2_counts": keyword2_counts,
        "pearson_coef": pearson_coef,
        "p_value": p_value,
        "explanation": explanation,
        "line_data": line_data,
    })

def local_fallback_analysis(article):
    """
    本機備援分析邏輯：當不用 AI 時，用關鍵字比對快速算出情緒分數。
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
        "ai_summary": "因 API 額度限制，系統已自動啟用「本機備援模組」快速推估此篇新聞的情緒與網民可能反應。",
    }

def technews_comment_sentiment(request):
    categories = ['全部', '半導體', '網路', '智慧手機', '零組件', '財經', '尖端科技']

    keyword = request.GET.get("keyword", "").strip()
    category = request.GET.get("category", "全部").strip()

    articles = TechNewsArticle.objects.select_related("sentiment").all()

    if category and category != "全部":
        articles = articles.filter(category=category)

    if keyword:
        articles = articles.filter(
            Q(title__icontains=keyword) |
            Q(content__icontains=keyword) |
            Q(summary__icontains=keyword) |
            Q(keywords__icontains=keyword) |
            Q(companies__icontains=keyword) |
            Q(people__icontains=keyword)
        )

    total_articles = articles.count()

    articles_to_display = articles.order_by("-date", "-id")[:60]
    
    # 確保這 60 筆新聞都有分析資料，如果沒有，就用備援模組直接幫他們補上
    for article in articles_to_display:
        if not hasattr(article, 'sentiment') or not article.sentiment.is_analyzed:
            fallback_data = local_fallback_analysis(article)
            TechNewsSentiment.objects.update_or_create(
                article=article,
                defaults={
                    **fallback_data,
                    "is_analyzed": True,
                    "analyzed_at": timezone.now(),
                }
            )
            
    # 重新撈取確保抓到最新的 sentiment
    analyzed_articles = articles.filter(sentiment__is_analyzed=True).count()
    articles_to_display = articles.order_by("-date", "-id")[:60]

    context = {
        "categories": categories,
        "articles": articles_to_display,
        "keyword": keyword,
        "selected_category": category,
        "total_articles": total_articles,
        "analyzed_articles": analyzed_articles,
    }

    return render(request, "app_dashboard/technews_comment_sentiment.html", context)

from django.utils import timezone

@csrf_exempt
def api_analyze_article_sentiment(request):
    """
    接收前端請求，即時使用 AI 分析單篇文章情緒
    """
    if request.method != "POST":
        return JsonResponse({"error": "必須使用 POST 方法"}, status=405)

    try:
        data = json.loads(request.body)
        article_id = data.get("article_id")
        
        if not article_id:
            return JsonResponse({"error": "缺少 article_id"}, status=400)
            
        article = TechNewsArticle.objects.get(id=article_id)
        
    except Exception as e:
        return JsonResponse({"error": f"找不到新聞或資料格式錯誤: {str(e)}"}, status=400)

    # 取得 API Key
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        api_key = getattr(settings, "GEMINI_API_KEY", "")
        
    if not api_key:
        return JsonResponse({"error": "伺服器缺少 GEMINI_API_KEY 設定"}, status=500)

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        "gemini-2.5-flash:generateContent"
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
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 1024}
    }

    try:
        response = requests.post(url, json=payload, timeout=45)
        
        if response.status_code != 200:
            return JsonResponse({"error": f"Gemini API 錯誤 ({response.status_code}): {response.text}"}, status=500)
            
        result_data = response.json()
        text = result_data["candidates"][0]["content"]["parts"][0]["text"]
        
        # Parse JSON
        text = text.replace("```json", "").replace("```", "").strip()
        match = re.search(r"\{.*\}", text, re.S)
        if not match:
            return JsonResponse({"error": "AI 回傳格式錯誤 (找不到 JSON)"}, status=500)
            
        parsed = json.loads(match.group(0))
        
        # 正規化分數
        for field in ["positive_score", "negative_score", "neutral_score", "cheer_up", "happy", "mixed", "dumbfounded", "angry", "sad"]:
            try:
                parsed[field] = float(parsed.get(field, 0))
            except:
                parsed[field] = 0

        # 更新或建立 Sentiment
        sentiment, _ = TechNewsSentiment.objects.update_or_create(
            article=article,
            defaults={
                "positive_score": parsed.get("positive_score", 0),
                "negative_score": parsed.get("negative_score", 0),
                "neutral_score": parsed.get("neutral_score", 0),
                "cheer_up": parsed.get("cheer_up", 0),
                "happy": parsed.get("happy", 0),
                "mixed": parsed.get("mixed", 0),
                "dumbfounded": parsed.get("dumbfounded", 0),
                "angry": parsed.get("angry", 0),
                "sad": parsed.get("sad", 0),
                "ai_summary": str(parsed.get("ai_summary", "")),
                "is_analyzed": True,
                "analyzed_at": timezone.now(),
            },
        )
        
        # 更新 Article 關鍵字
        article.keywords = str(parsed.get("keywords", ""))
        article.companies = str(parsed.get("companies", ""))
        article.people = str(parsed.get("people", ""))
        article.save()

        return JsonResponse({"status": "success", "message": "分析完成"})
        
    except Exception as e:
        return JsonResponse({"error": f"API 呼叫或解析失敗: {str(e)}"}, status=500)


# =========================
# 爬取狀態 & 手動觸發
# =========================

def crawl_status(request):
    """爬取狀態頁面：顯示排程資訊 + 歷次記錄"""
    import threading

    crawl_logs = CrawlLog.objects.all()[:20]

    # 取得排程器資訊
    scheduler_info = {
        "is_running": False,
        "next_run_time": None,
    }

    try:
        from app_dashboard.scheduler import scheduler
        if scheduler and scheduler.running:
            scheduler_info["is_running"] = True
            job = scheduler.get_job("daily_crawl_job")
            if job and job.next_run_time:
                scheduler_info["next_run_time"] = job.next_run_time.strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
    except Exception:
        pass

    # 檢查是否有正在執行的爬取
    is_crawling = CrawlLog.objects.filter(status="running").exists()

    context = {
        "crawl_logs": crawl_logs,
        "scheduler_info": scheduler_info,
        "is_crawling": is_crawling,
    }

    return render(request, "app_dashboard/crawl_status.html", context)


@csrf_exempt
def api_trigger_crawl(request):
    """手動觸發爬取 API"""
    import threading
    from django.core.management import call_command

    if request.method != "POST":
        return JsonResponse({"error": "請使用 POST"}, status=405)

    # 檢查是否已有正在執行的爬取
    if CrawlLog.objects.filter(status="running").exists():
        return JsonResponse({"error": "已經有爬取正在執行中，請稍後再試"})

    days = int(request.POST.get("days", 1))

    def _run_crawl():
        try:
            call_command("daily_crawl", days=days)
        except Exception as e:
            print(f"手動爬取失敗: {e}")

    # 在背景執行緒中執行，避免阻塞 HTTP 回應
    thread = threading.Thread(target=_run_crawl, daemon=True)
    thread.start()

    return JsonResponse({
        "status": "started",
        "message": f"已開始爬取最近 {days} 天的新聞，請稍後重新整理此頁面查看結果",
    })

# =========================
# W14 Agentic AI
# =========================

def agent_chat_page(request):
    """
    Renders the TechInsight Agent chat interface.
    """
    return render(request, "app_dashboard/agent_chat.html")

@csrf_exempt
def agent_api(request):
    """
    Handles AJAX POST requests to the Agentic AI.
    """
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            user_message = data.get("message", "")
            if not user_message:
                return JsonResponse({"error": "Message is empty"}, status=400)

            print(f"=== [TechInsight Agent] 開始處理請求 ===")
            print(f"User Message: {user_message}")

            from app_dashboard.agent_core.agent import run_agent_native_function_calling
            bot_reply = run_agent_native_function_calling(user_message)

            print(f"=== [TechInsight Agent] 請求處理完成 ===")
            return JsonResponse({"reply": bot_reply})
        except Exception as e:
            print(f"=== [TechInsight Agent] 發生錯誤: {str(e)} ===")
            return JsonResponse({"error": str(e)}, status=500)

    return JsonResponse({"error": "Only POST requests are allowed"}, status=405)

# =========================
# W18 Feature App: 電影口碑分析
# =========================

def movie_analysis(request):
    from .models import MovieReview
    from django.db.models import Count, Avg
    from datetime import datetime, timedelta
    import jieba
    from collections import Counter
    from itertools import combinations

    movies = MovieReview.objects.values_list('movie_name', flat=True).distinct()
    all_movies = list(movies) if movies else []

    selected_movie = request.GET.get('movie')
    if not selected_movie and all_movies:
        selected_movie = all_movies[0]

    # === 全域統計 (數據概覽卡片) ===
    total_movies = len(all_movies)
    total_reviews = MovieReview.objects.count()
    global_ptt_avg = MovieReview.objects.filter(platform="PTT電影版").aggregate(avg=Avg('rating'))['avg'] or 0
    global_dcard_avg = MovieReview.objects.filter(platform="PTT八卦版").aggregate(avg=Avg('rating'))['avg'] or 0

    empty_context = {
        "all_movies": all_movies, "selected_movie": selected_movie or "",
        "recent_reviews": [], "ptt_rating_data": [0]*5, "dcard_rating_data": [0]*5,
        "trend_labels": [], "ptt_trend_data": [], "dcard_trend_data": [],
        "sentiment_counts": [0, 0, 0], "keyword_labels": [], "keyword_data": [],
        "total_movies": total_movies, "total_reviews": total_reviews,
        "global_ptt_avg": round(global_ptt_avg, 1), "global_dcard_avg": round(global_dcard_avg, 1),
        "ptt_avg": 0, "dcard_avg": 0,
        "weekly_labels": [], "weekly_ptt": [], "weekly_dcard": [],
        "wordcloud_data": [], "co_occurrence": [],
    }

    if not selected_movie:
        return render(request, "app_dashboard/movie_analysis.html", empty_context)

    reviews = MovieReview.objects.filter(movie_name=selected_movie)
    review_list = list(reviews.values('platform', 'rating', 'content', 'sentiment', 'date'))

    # === 1. 星級分佈 (原有) ===
    ptt_ratings = [0]*5
    dcard_ratings = [0]*5
    ptt_rating_sum, ptt_rating_count = 0, 0
    dcard_rating_sum, dcard_rating_count = 0, 0

    for r in review_list:
        idx = r['rating'] - 1
        if 0 <= idx <= 4:
            if r['platform'] == "PTT電影版":
                ptt_ratings[idx] += 1
                ptt_rating_sum += r['rating']
                ptt_rating_count += 1
            else:
                dcard_ratings[idx] += 1
                dcard_rating_sum += r['rating']
                dcard_rating_count += 1

    ptt_avg = round(ptt_rating_sum / ptt_rating_count, 1) if ptt_rating_count else 0
    dcard_avg = round(dcard_rating_sum / dcard_rating_count, 1) if dcard_rating_count else 0

    # === 2. 每日聲量趨勢 (原有) ===
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=29)
    trend_labels = [(start_date + timedelta(days=i)).strftime('%m/%d') for i in range(30)]
    ptt_trend_dict = {label: 0 for label in trend_labels}
    dcard_trend_dict = {label: 0 for label in trend_labels}

    daily_stats = reviews.filter(date__gte=start_date).values('date', 'platform').annotate(count=Count('id'))
    for stat in daily_stats:
        date_str = stat['date'].strftime('%m/%d')
        if date_str in trend_labels:
            if stat['platform'] == 'PTT電影版':
                ptt_trend_dict[date_str] = stat['count']
            else:
                dcard_trend_dict[date_str] = stat['count']

    ptt_trend_data = [ptt_trend_dict[label] for label in trend_labels]
    dcard_trend_data = [dcard_trend_dict[label] for label in trend_labels]

    # === 3. 情緒佔比 (新增 - Donut Chart) ===
    sentiment_counts = {"positive": 0, "neutral": 0, "negative": 0}
    all_text = ""
    for r in review_list:
        s = r.get('sentiment', 'neutral')
        if s in sentiment_counts:
            sentiment_counts[s] += 1
        all_text += " " + (r['content'] or "")

    # === 4. 結巴斷詞 Top 10 關鍵字 (新增 - Bar Chart) ===
    stop_words = [
        "的", "了", "是", "我", "你", "他", "在", "有", "就", "不", "也", "很", "都",
        "電影", "這部", "看", "覺得", "好", "雷", "普", "防雷", "心得", "分享",
        "Re", "好雷", "好無", "負雷", "請益", "資訊", "新聞", "討論", "閒聊",
        "一個", "什麼", "可以", "沒有", "這個", "那個", "還是", "知道", "如果",
        "因為", "所以", "但是", "雖然", "已經", "應該", "而且", "或者", "尚無",
        "相關", "評論", "to", "the", "of", "and", "is", "in", "it", "for",
    ]
    words = jieba.lcut(all_text)
    words = [w.strip() for w in words if len(w.strip()) >= 2 and w.strip() not in stop_words]
    word_freq = Counter(words)
    top_words = word_freq.most_common(10)
    keyword_labels = [w[0] for w in top_words]
    keyword_data = [w[1] for w in top_words]

    # === 5. 文字雲數據 (新增 - Word Cloud) ===
    wordcloud_data = [{"text": w, "size": c} for w, c in word_freq.most_common(60)]

    # === 6. 關鍵字共現分析 (新增 - Bubble Chart) ===
    co_counter = Counter()
    for r in review_list:
        text = r['content'] or ""
        r_words = list(set(w for w in jieba.lcut(text) if len(w) >= 2 and w not in stop_words))
        for pair in combinations(sorted(r_words[:15]), 2):
            co_counter[pair] += 1
    co_occurrence = [{"source": p[0], "target": p[1], "count": c} for p, c in co_counter.most_common(15)]

    # === 7. 每週聲量對比 (新增 - Stacked Bar) ===
    week_start = end_date - timedelta(days=83)  # ~12 weeks
    weekly_labels = []
    weekly_ptt = []
    weekly_dcard = []
    for i in range(12):
        ws = week_start + timedelta(weeks=i)
        we = ws + timedelta(days=6)
        label = ws.strftime('%m/%d')
        weekly_labels.append(label)
        ptt_c = reviews.filter(date__gte=ws, date__lte=we, platform="PTT電影版").count()
        dcard_c = reviews.filter(date__gte=ws, date__lte=we, platform="PTT八卦版").count()
        weekly_ptt.append(ptt_c)
        weekly_dcard.append(dcard_c)

    recent_reviews = reviews.order_by('-date')[:10]

    return render(request, "app_dashboard/movie_analysis.html", {
        "all_movies": all_movies,
        "selected_movie": selected_movie,
        "recent_reviews": recent_reviews,
        # 原有
        "ptt_rating_data": ptt_ratings,
        "dcard_rating_data": dcard_ratings,
        "trend_labels": trend_labels,
        "ptt_trend_data": ptt_trend_data,
        "dcard_trend_data": dcard_trend_data,
        # 新增 - 概覽卡片
        "total_movies": total_movies,
        "total_reviews": total_reviews,
        "global_ptt_avg": round(global_ptt_avg, 1),
        "global_dcard_avg": round(global_dcard_avg, 1),
        "ptt_avg": ptt_avg,
        "dcard_avg": dcard_avg,
        # 新增 - 情緒佔比
        "sentiment_counts": [sentiment_counts["positive"], sentiment_counts["neutral"], sentiment_counts["negative"]],
        # 新增 - 關鍵字
        "keyword_labels": keyword_labels,
        "keyword_data": keyword_data,
        # 新增 - 文字雲
        "wordcloud_data": json.dumps(wordcloud_data, ensure_ascii=False),
        # 新增 - 共現分析
        "co_occurrence": json.dumps(co_occurrence, ensure_ascii=False),
        # 新增 - 每週聲量
        "weekly_labels": weekly_labels,
        "weekly_ptt": weekly_ptt,
        "weekly_dcard": weekly_dcard,
    })


import os
from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
def api_analyze_movie_reviews(request):
    if request.method != "POST":
        return JsonResponse({"status": "error", "message": "Method not allowed"}, status=405)

    try:
        data = json.loads(request.body)
        movie_name = data.get("movie_name")
        if not movie_name: return JsonResponse({"status": "error", "message": "Missing movie_name"}, status=400)

        from django.conf import settings
        api_key = os.environ.get("GEMINI_API_KEY") or getattr(settings, "GEMINI_API_KEY", "")
        if not api_key: return JsonResponse({"status": "error", "message": "Gemini API Key not configured"}, status=500)

        from .models import MovieReview
        ptt_reviews = list(MovieReview.objects.filter(movie_name=movie_name, platform="PTT電影版").values_list('content', flat=True)[:20])
        gossip_reviews = list(MovieReview.objects.filter(movie_name=movie_name, platform="PTT八卦版").values_list('content', flat=True)[:20])

        ptt_str = chr(10).join(ptt_reviews)
        gossip_str = chr(10).join(gossip_reviews)

        prompt = f"""你是一位專業的電影輿情分析師。請分析以下電影《{movie_name}》在 PTT 不同看板的評論差異。
請找出這部電影在「PTT 電影版 (Movie)」（影迷專業觀點）與「PTT 八卦版 (Gossiping)」（大眾輿論觀點）的評價是否有明顯落差？
他們各自稱讚或批評的點是什麼？

【PTT 電影版 評論抽樣】
{ptt_str}

【PTT 八卦版 評論抽樣】
{gossip_str}

請用繁體中文，以生動的語氣撰寫一份 Markdown 格式的綜合評價報告。
結構可以包含：
1. 總體評價趨勢
2. 電影版影迷觀點分析
3. 八卦版大眾觀點分析
4. 兩個社群的口碑差異推測"""

        from google import genai
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
        )
        return JsonResponse({"status": "success", "analysis_result": response.text})

    except Exception as e:
        error_msg = str(e)
        if "429" in error_msg or "ResourceExhausted" in error_msg or "quota" in error_msg.lower():
            return JsonResponse({
                "status": "error", 
                "message": "⚠️ API 免費額度目前達到限制（冷卻中）。\n請等待大約 30 秒至 1 分鐘後，再點擊重新分析！"
            }, status=429)
        return JsonResponse({"status": "error", "message": error_msg}, status=500)

def project_intro(request):
    return render(request, "app_dashboard/project_intro.html")
