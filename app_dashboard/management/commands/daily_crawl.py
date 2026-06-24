"""
每日自動爬取 TechNews 新聞的 Django Management Command

用法：
    python manage.py daily_crawl              # 爬取最近 1 天的新聞
    python manage.py daily_crawl --days 3     # 爬最近 3 天
    python manage.py daily_crawl --pages 5    # 每個分類最多爬 5 頁
"""

import os
import re
import time
import hashlib
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from itertools import combinations
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup
from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

try:
    import jieba
except ImportError:
    jieba = None

from app_dashboard.models import (
    CrawlLog,
    KeywordRank,
    PersonRank,
    KeywordRelation,
    CompanyAnalysis,
    SentimentAnalysis,
    NewsData,
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/147.0.0.0 Safari/537.36"
    )
}

CATEGORY_URLS = {
    "半導體": "https://technews.tw/category/semiconductor/",
    "網路": "https://technews.tw/category/internet/",
    "智慧手機": "https://technews.tw/category/smartphone/",
    "零組件": "https://technews.tw/category/component/",
    "財經": "https://finance.technews.tw/",
    "尖端科技": "https://technews.tw/category/cutting-edge/",
}


# ============================================================
# 工具函式
# ============================================================

def clean_text(text):
    if not text:
        return ""
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def tokenize_zh(text):
    """用 jieba 分詞"""
    if jieba is None:
        return ""
    text = clean_text(text)
    words = jieba.lcut(text)
    words = [w.strip() for w in words if w.strip()]
    return " ".join(words)


def parse_date_from_text(date_text):
    """解析中文日期格式，例如：2026 年 04 月 15 日 10:30"""
    if not date_text:
        return None
    match = re.search(r"(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日", date_text)
    if match:
        y, m, d = match.groups()
        return f"{int(y):04d}-{int(m):02d}-{int(d):02d}"
    # ISO 格式
    match = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", date_text)
    if match:
        y, m, d = match.groups()
        return f"{int(y):04d}-{int(m):02d}-{int(d):02d}"
    return None


def make_item_id(link):
    """根據 link 產生 item_id"""
    return hashlib.md5(link.encode("utf-8")).hexdigest()[:16]


class Command(BaseCommand):
    help = "每日自動爬取 TechNews 新聞，更新 CSV 與資料庫分析資料"

    def add_arguments(self, parser):
        parser.add_argument(
            "--days",
            type=int,
            default=1,
            help="要爬最近幾天的新聞，預設 1 天",
        )
        parser.add_argument(
            "--pages",
            type=int,
            default=5,
            help="每個分類最多爬幾頁，預設 5 頁",
        )
        parser.add_argument(
            "--skip-analysis",
            action="store_true",
            help="跳過重新計算分析資料",
        )

    def handle(self, *args, **options):
        days = options["days"]
        max_pages = options["pages"]
        skip_analysis = options["skip_analysis"]
        stop_date = (datetime.today() - timedelta(days=days)).date()

        # 建立爬取記錄
        crawl_log = CrawlLog.objects.create(
            status="running",
            log_message=f"開始爬取最近 {days} 天的新聞...",
        )

        session = requests.Session()
        session.headers.update(HEADERS)

        try:
            # ==============================
            # 第一步：爬取新聞文章
            # ==============================
            self.stdout.write(self.style.WARNING(
                f"\n========== 開始爬取 TechNews 最近 {days} 天新聞 ==========\n"
            ))

            new_articles = []

            for category_name, category_url in CATEGORY_URLS.items():
                self.stdout.write(f"\n--- 分類：{category_name} ---")
                articles = self._crawl_category(
                    session, category_name, category_url,
                    stop_date, max_pages
                )
                new_articles.extend(articles)
                self.stdout.write(f"  {category_name} 取得 {len(articles)} 篇文章")

            self.stdout.write(f"\n爬取完成，共取得 {len(new_articles)} 篇文章")

            if not new_articles:
                crawl_log.status = "success"
                crawl_log.finished_at = timezone.now()
                crawl_log.articles_created = 0
                crawl_log.articles_updated = 0
                crawl_log.log_message = "爬取完成，沒有新文章"
                crawl_log.save()
                self.stdout.write(self.style.SUCCESS("沒有新文章，結束"))
                return

            # ==============================
            # 第二步：更新 CSV 檔案
            # ==============================
            self.stdout.write(self.style.WARNING("\n更新 CSV 檔案..."))
            created_csv, updated_csv = self._update_csv(new_articles)
            self.stdout.write(f"  CSV 新增 {created_csv} 篇，更新 {updated_csv} 篇")

            # ==============================
            # 第三步：寫入 NewsData DB
            # ==============================
            self.stdout.write(self.style.WARNING("\n寫入 NewsData 資料庫..."))
            created_db, updated_db = self._update_newsdata_db(new_articles)
            self.stdout.write(f"  DB 新增 {created_db} 篇，更新 {updated_db} 篇")

            # ==============================
            # 第四步：重新生成衍生 CSV
            # ==============================
            self.stdout.write(self.style.WARNING("\n重新生成衍生 CSV..."))
            self._regenerate_derived_csv()

            # ==============================
            # 第五步：重新計算分析資料
            # ==============================
            if not skip_analysis:
                self.stdout.write(self.style.WARNING("\n重新計算分析資料..."))
                self._recalculate_analysis()

            # ==============================
            # 第六步：重新載入 DataFrame 快取
            # ==============================
            self.stdout.write(self.style.WARNING("\n重新載入 DataFrame 快取..."))
            self._reload_dataframe()

            # 更新爬取記錄
            total_created = created_csv
            total_updated = updated_csv
            crawl_log.status = "success"
            crawl_log.finished_at = timezone.now()
            crawl_log.articles_created = total_created
            crawl_log.articles_updated = total_updated
            crawl_log.log_message = (
                f"爬取完成！新增 {total_created} 篇，更新 {total_updated} 篇"
            )
            crawl_log.save()

            self.stdout.write(self.style.SUCCESS(
                f"\n[DONE] 全部完成！新增 {total_created} 篇，更新 {total_updated} 篇"
            ))

        except Exception as e:
            crawl_log.status = "failed"
            crawl_log.finished_at = timezone.now()
            crawl_log.log_message = f"爬取失敗：{str(e)}"
            crawl_log.save()
            self.stdout.write(self.style.ERROR(f"\n[FAIL] 爬取失敗: {e}"))
            raise

    # ============================================================
    # 爬取邏輯
    # ============================================================

    def _crawl_category(self, session, category_name, category_url, stop_date, max_pages):
        """爬取某分類的文章"""
        articles = []
        seen_links = set()

        for page in range(1, max_pages + 1):
            if page == 1:
                url = category_url
            else:
                url = urljoin(category_url, f"page/{page}/")

            self.stdout.write(f"  [頁面] {url}")

            try:
                resp = session.get(url, timeout=20)
                resp.raise_for_status()
                soup = BeautifulSoup(resp.text, "html.parser")
            except Exception as e:
                self.stdout.write(f"  分類頁讀取失敗: {e}")
                continue

            # 抓文章連結
            candidates = soup.select("h1 a, h2 a, h3 a")
            page_links = []

            for a in candidates:
                href = a.get("href")
                title = clean_text(a.get_text())
                if not href or not title:
                    continue
                if "/category/" in href:
                    continue

                valid_domains = [
                    "https://technews.tw/",
                    "https://finance.technews.tw/",
                    "https://ccc.technews.tw/",
                    "https://infosecu.technews.tw/",
                ]
                if any(href.startswith(d) for d in valid_domains):
                    if href not in seen_links:
                        seen_links.add(href)
                        page_links.append(href)

            # 逐篇解析文章
            should_stop = False
            old_count = 0

            for link in page_links:
                article = self._parse_article(session, link, category_name)
                if article is None:
                    continue

                art_date = datetime.strptime(article["date"], "%Y-%m-%d").date()
                if art_date < stop_date:
                    old_count += 1
                    if old_count >= 3:
                        should_stop = True
                        break
                    continue

                articles.append(article)
                time.sleep(0.5)

            time.sleep(0.8)

            if should_stop:
                break

        # 用 link 去重
        unique = {}
        for a in articles:
            unique[a["link"]] = a
        return list(unique.values())

    def _parse_article(self, session, url, category_name):
        """解析單篇文章"""
        try:
            resp = session.get(url, timeout=20)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
        except Exception as e:
            self.stdout.write(f"    文章讀取失敗: {url} -> {e}")
            return None

        # 標題
        title_tag = soup.find(["h1", "h2"])
        title = clean_text(title_tag.get_text()) if title_tag else ""

        # 日期
        whole_text = soup.get_text(" ", strip=True)
        date = None
        date_match = re.search(
            r"發布日期\s+(\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日"
            r"(?:\s*\d{1,2}:\d{2})?)",
            whole_text
        )
        if date_match:
            date = parse_date_from_text(date_match.group(1))

        if not date:
            # 嘗試從 meta 標籤
            meta_tag = soup.select_one(
                'meta[property="article:published_time"]'
            )
            if meta_tag:
                date = parse_date_from_text(meta_tag.get("content", ""))

        # 作者
        author = ""
        author_match = re.search(r"作者\s+([^\|]+)", whole_text)
        if author_match:
            author = clean_text(author_match.group(1))

        # 內文
        paragraphs = soup.select(
            "article p, .entry-content p, .post-content p, .td-post-content p"
        )
        content_list = [clean_text(p.get_text()) for p in paragraphs if clean_text(p.get_text())]
        content = " ".join(content_list)

        if len(content) < 50:
            content = whole_text

        if not title or not date or not content:
            return None

        # jieba 分詞
        tokens_v2 = tokenize_zh(content)

        return {
            "date": date,
            "category": category_name,
            "title": title,
            "link": url,
            "author": author,
            "content": content,
            "tokens_v2": tokens_v2,
        }

    # ============================================================
    # CSV 更新
    # ============================================================

    def _update_csv(self, new_articles):
        """更新 April_technews.csv，回傳 (created, updated)"""
        csv_path = os.path.join(
            settings.BASE_DIR, "app_dashboard", "dataset", "April_technews.csv"
        )

        # 讀取既有 CSV
        if os.path.exists(csv_path):
            existing_df = pd.read_csv(csv_path, sep="|")
            existing_links = set(existing_df["link"].dropna().tolist())
        else:
            existing_df = pd.DataFrame()
            existing_links = set()

        # 分出新增與更新
        created = 0
        updated = 0
        new_rows = []

        for article in new_articles:
            if article["link"] in existing_links:
                # 更新：先刪除舊的再附加新的
                existing_df = existing_df[existing_df["link"] != article["link"]]
                updated += 1
            else:
                created += 1

            new_rows.append(article)

        if new_rows:
            new_df = pd.DataFrame(new_rows)
            if not existing_df.empty:
                combined_df = pd.concat([existing_df, new_df], ignore_index=True)
            else:
                combined_df = new_df

            combined_df = combined_df.drop_duplicates(subset=["link"]).copy()
            combined_df["date"] = pd.to_datetime(combined_df["date"]).dt.strftime("%Y-%m-%d")
            combined_df = combined_df.sort_values(
                ["date", "category"], ascending=[True, True]
            ).reset_index(drop=True)

            combined_df.to_csv(csv_path, sep="|", index=False, encoding="utf-8-sig")

        return created, updated

    def _regenerate_derived_csv(self):
        """將新爬取的資料合併到既有的衍生 CSV，不覆蓋原始資料"""
        csv_path = os.path.join(
            settings.BASE_DIR, "app_dashboard", "dataset", "April_technews.csv"
        )

        if not os.path.exists(csv_path):
            return

        df_new = pd.read_csv(csv_path, sep="|")
        df_new["date"] = pd.to_datetime(df_new["date"], errors="coerce")

        # --- technews_14days.csv：合併而非覆蓋 ---
        csv_14_path = os.path.join(
            settings.BASE_DIR, "app_dashboard", "dataset", "technews_14days.csv"
        )

        if os.path.exists(csv_14_path):
            # 讀取原有的 technews_14days.csv
            df_existing_14 = pd.read_csv(csv_14_path, sep="|")
            df_existing_14["date"] = pd.to_datetime(df_existing_14["date"], errors="coerce")

            # 合併新舊資料（用 link 或 title 去重）
            if "link" in df_existing_14.columns and "link" in df_new.columns:
                df_combined = pd.concat([df_existing_14, df_new], ignore_index=True)
                df_combined = df_combined.drop_duplicates(subset=["link"], keep="last")
            else:
                df_combined = pd.concat([df_existing_14, df_new], ignore_index=True)
                df_combined = df_combined.drop_duplicates(subset=["title", "date"], keep="last")
        else:
            df_combined = df_new.copy()

        df_combined["date"] = pd.to_datetime(df_combined["date"], errors="coerce")
        df_combined = df_combined.sort_values("date", ascending=True).reset_index(drop=True)
        df_combined["date"] = df_combined["date"].dt.strftime("%Y-%m-%d")

        df_combined.to_csv(csv_14_path, sep="|", index=False, encoding="utf-8-sig")
        self.stdout.write(f"  technews_14days.csv: {len(df_combined)} 篇（合併後）")

        # --- top_person.csv：用合併後的完整資料重新計算 ---
        df_all = df_combined.copy()
        df_all["date"] = pd.to_datetime(df_all["date"], errors="coerce")

        person_list = [
            "黃仁勳", "馬斯克", "蘇姿丰", "庫克", "郭台銘", "張忠謀", "魏哲家",
            "Jensen Huang", "Elon Musk", "Lisa Su", "Tim Cook",
        ]
        categories = ["半導體", "網路", "智慧手機", "零組件", "財經", "尖端科技"]

        rows = []
        for cate in categories:
            cate_df = df_all[df_all["category"] == cate] if cate != "全部" else df_all
            person_counts = Counter()
            for _, row in cate_df.iterrows():
                text = f"{row['title']} {row['content']}"
                for person in person_list:
                    count = text.count(person)
                    if count > 0:
                        person_counts[person] += count

            top_keys = person_counts.most_common(10)
            rows.append({"category": cate, "top_keys": str(top_keys)})

        top_person_path = os.path.join(
            settings.BASE_DIR, "app_dashboard", "dataset", "top_person.csv"
        )
        pd.DataFrame(rows).to_csv(top_person_path, index=False, encoding="utf-8-sig")
        self.stdout.write("  top_person.csv 已更新")

        # --- company_stats.csv：用合併後的完整資料重新計算 ---
        whitelist_path = os.path.join(
            settings.BASE_DIR, "app_dashboard", "dataset", "company_whitelist.txt"
        )
        if os.path.exists(whitelist_path):
            with open(whitelist_path, "r", encoding="utf-8") as f:
                companies = [line.strip() for line in f if line.strip()]
        else:
            companies = [
                "台積電", "TSMC", "輝達", "NVIDIA", "Google", "Meta",
                "SpaceX", "OpenAI", "Anthropic", "ASML", "聯發科", "鴻海", "Sony",
            ]

        company_article_count = Counter()
        company_mention_count = Counter()

        for _, row in df_all.iterrows():
            text = str(row["content"])
            text = re.sub(r"從這裡可透過《Google 新聞》追蹤 TechNews.*", "", text)
            text = re.sub(r"（首圖來源.*?）", "", text)

            for company in companies:
                if re.fullmatch(r"[A-Za-z0-9_]+", company):
                    pattern = r"(?<![A-Za-z0-9])" + re.escape(company) + r"(?![A-Za-z0-9])"
                    matches = re.findall(pattern, text, re.I)
                else:
                    matches = re.findall(re.escape(company), text)

                if matches:
                    company_article_count[company] += 1
                    company_mention_count[company] += len(matches)

        sorted_companies = sorted(
            company_mention_count.items(), key=lambda x: x[1], reverse=True
        )
        result_rows = []
        for company, count in sorted_companies:
            result_rows.append({
                "company": company,
                "mentions": count,
                "articles": company_article_count[company],
            })

        company_stats_path = os.path.join(
            settings.BASE_DIR, "app_dashboard", "dataset", "company_stats.csv"
        )
        pd.DataFrame(result_rows).to_csv(
            company_stats_path, index=False, encoding="utf-8-sig"
        )
        self.stdout.write(f"  company_stats.csv 已更新")

    # ============================================================
    # DB 更新
    # ============================================================

    def _update_newsdata_db(self, new_articles):
        """寫入 NewsData 表"""
        created = 0
        updated = 0

        for article in new_articles:
            item_id = make_item_id(article["link"])

            try:
                obj, was_created = NewsData.objects.update_or_create(
                    item_id=item_id,
                    defaults={
                        "date": article["date"],
                        "category": article["category"],
                        "title": article["title"],
                        "content": article["content"],
                        "tokens_v2": article["tokens_v2"],
                        "link": article["link"],
                    },
                )
                if was_created:
                    created += 1
                else:
                    updated += 1
            except Exception as e:
                self.stdout.write(f"    DB 寫入失敗: {article['link']} -> {e}")

        return created, updated

    def _recalculate_analysis(self):
        """重新計算所有分析表（KeywordRank, PersonRank, etc.）"""
        articles = NewsData.objects.all()
        article_count = articles.count()
        self.stdout.write(f"  分析文章數：{article_count}")

        if article_count == 0:
            self.stdout.write("  沒有資料可分析，跳過")
            return

        # --- 清空舊分析資料 ---
        KeywordRank.objects.all().delete()
        PersonRank.objects.all().delete()
        KeywordRelation.objects.all().delete()
        CompanyAnalysis.objects.all().delete()
        SentimentAnalysis.objects.all().delete()

        # --- 1. 熱門關鍵詞排行 ---
        stopwords = {
            "的", "了", "在", "是", "和", "與", "及", "也", "就", "都", "而", "或",
            "為", "以", "對", "將", "中", "上", "下", "到", "從", "等", "被", "讓",
            "公司", "表示", "指出", "市場", "產品", "技術", "相關", "目前", "今年",
        }

        keyword_counter = Counter()
        keyword_article_counter = Counter()
        category_keyword_counter = defaultdict(Counter)
        category_keyword_article_counter = defaultdict(Counter)

        for article in articles:
            tokens = article.tokens_v2.split() if article.tokens_v2 else []
            clean_tokens = [t.strip() for t in tokens if len(t.strip()) >= 2 and t.strip() not in stopwords]

            keyword_counter.update(clean_tokens)
            unique_tokens = set(clean_tokens)
            keyword_article_counter.update(unique_tokens)

            category_keyword_counter[article.category].update(clean_tokens)
            category_keyword_article_counter[article.category].update(unique_tokens)

        for keyword, count in keyword_counter.most_common(100):
            KeywordRank.objects.create(
                keyword=keyword, category="全部",
                count=count, article_count=keyword_article_counter[keyword],
            )

        for category, counter in category_keyword_counter.items():
            for keyword, count in counter.most_common(30):
                KeywordRank.objects.create(
                    keyword=keyword, category=category,
                    count=count,
                    article_count=category_keyword_article_counter[category][keyword],
                )

        self.stdout.write("  [OK] KeywordRank 完成")

        # --- 2. 熱門人物排行 ---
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
                person_name=person, category="全部",
                count=count, article_count=person_article_counter[person],
            )

        self.stdout.write("  [OK] PersonRank 完成")

        # --- 3. 公司分析 ---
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
                company_name=company, category="全部",
                mention_count=count, article_count=company_article_counter[company],
            )

        self.stdout.write("  [OK] CompanyAnalysis 完成")

        # --- 4. 關鍵詞關聯 ---
        top_keywords = [kw for kw, _ in keyword_counter.most_common(30)]
        relation_counter = Counter()

        for article in articles:
            tokens = article.tokens_v2.split() if article.tokens_v2 else []
            unique_tokens = set(tokens)

            appeared = [kw for kw in top_keywords if kw in unique_tokens or kw in article.content]
            for source, target in combinations(sorted(set(appeared)), 2):
                relation_counter[(source, target)] += 1

        for (source, target), count in relation_counter.most_common(100):
            KeywordRelation.objects.create(
                source_keyword=source, target_keyword=target,
                relation_count=count, category="全部",
            )

        self.stdout.write("  [OK] KeywordRelation 完成")

        # --- 5. 情緒分析 ---
        positive_words = [
            "成長", "上升", "創新", "突破", "增加", "強勁", "看好", "成功",
            "擴大", "領先", "復甦", "改善", "優勢",
        ]
        negative_words = [
            "下滑", "下降", "虧損", "衰退", "風險", "壓力", "失敗", "裁員",
            "減少", "疲弱", "延遲", "短缺", "危機",
        ]
        sentiment_keywords = ["AI", "台積電", "半導體", "輝達", "Google", "聯發科", "鴻海"]

        for keyword in sentiment_keywords:
            pos_count = neg_count = neu_count = total = 0

            for article in articles:
                text = f"{article.title} {article.content}"
                if keyword not in text:
                    continue
                total += 1
                pos_score = sum(text.count(w) for w in positive_words)
                neg_score = sum(text.count(w) for w in negative_words)
                if pos_score > neg_score:
                    pos_count += 1
                elif neg_score > pos_score:
                    neg_count += 1
                else:
                    neu_count += 1

            SentimentAnalysis.objects.create(
                keyword=keyword,
                positive_count=pos_count,
                negative_count=neg_count,
                neutral_count=neu_count,
                total_count=total,
            )

        self.stdout.write("  [OK] SentimentAnalysis 完成")

    def _reload_dataframe(self):
        """重新載入 views.py 中的 DataFrame 快取"""
        try:
            from app_dashboard import views
            views.reload_df_data()
            self.stdout.write("  [OK] DataFrame 快取已重新載入")
        except Exception as e:
            self.stdout.write(f"  [WARN] DataFrame 重新載入失敗: {e}")
