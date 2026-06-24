import re
from datetime import datetime,timedelta

import requests
from bs4 import BeautifulSoup
from django.core.management.base import BaseCommand

from app_dashboard.models import TechNewsArticle


CATEGORY_URLS = {
    "全部": "https://technews.tw/",
    "半導體": "https://technews.tw/category/semiconductor/",
    "網路": "https://technews.tw/category/internet/",
    "智慧手機": "https://technews.tw/category/smartphone/",
    "零組件": "https://technews.tw/category/component/",
    "財經": "https://technews.tw/category/finance/",
    "尖端科技": "https://technews.tw/category/cutting-edge/",
}


class Command(BaseCommand):
    help = "爬取 TechNews 新聞文章，供使用者留言情緒分析使用"

    def add_arguments(self, parser):
        parser.add_argument(
            "--pages",
            type=int,
            default=10,
            help="每個分類要爬幾頁，預設 10 頁",
        )

        parser.add_argument(
            "--days",
            type=int,
            default=30,
            help="要爬最近幾天內的新聞，預設 30 天",
        )

    def handle(self, *args, **options):
        pages = options["pages"]
        days = options["days"]
        start_date = datetime.now().date() - timedelta(days=days)

        total_created = 0
        total_updated = 0
        total_skipped = 0

        self.stdout.write(self.style.WARNING(f"開始爬取 TechNews 最近 {days} 天新聞..."))
        self.stdout.write(f"只保留日期 >= {start_date} 的文章")

        self.stdout.write(self.style.WARNING("開始爬取 TechNews 新聞..."))

        for category, base_url in CATEGORY_URLS.items():
            self.stdout.write(f"\n分類：{category}")

            for page in range(1, pages + 1):
                if page == 1:
                    list_url = base_url
                else:
                    list_url = f"{base_url}page/{page}/"

                self.stdout.write(f"爬取列表：{list_url}")

                article_links = self.get_article_links(list_url)

                for article_item in article_links:
                    article_data = self.parse_article(
                        article_item["url"],
                        category,
                        list_date=article_item.get("date")
                    )

                    if not article_data:
                        continue

                    # 如果文章有日期，而且日期早於指定天數，就略過
                    if article_data["date"] and article_data["date"] < start_date:
                        total_skipped += 1
                        self.stdout.write(f"略過舊文章：{article_data['date']} {article_data['title']}")
                        continue

                    obj, created = TechNewsArticle.objects.update_or_create(
                        url=article_data["url"],
                        defaults={
                            "title": article_data["title"],
                            "category": article_data["category"],
                            "date": article_data["date"],
                            "summary": article_data["summary"],
                            "content": article_data["content"],
                            "source": "TechNews",
                        },
                    )

                    if created:
                        total_created += 1
                        self.stdout.write(self.style.SUCCESS(f"新增：{obj.title}"))
                    else:
                        total_updated += 1
                        self.stdout.write(f"更新：{obj.title}")

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                f"完成！新增 {total_created} 筆，更新 {total_updated} 筆，略過舊文章 {total_skipped} 筆"
            )
        )

    def fetch_html(self, url):
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }

        try:
            response = requests.get(url, headers=headers, timeout=15)
            response.raise_for_status()
            response.encoding = "utf-8"
            return response.text
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"讀取失敗：{url}，原因：{e}"))
            return None

    def get_article_links(self, list_url):
        html = self.fetch_html(list_url)

        if not html:
            return []

        soup = BeautifulSoup(html, "html.parser")
        results = []

        # TechNews 列表頁常見文章區塊
        article_blocks = soup.select("article, .post, .entry")

        for block in article_blocks:
            a = block.select_one("h1.entry-title a, h2.entry-title a, h3.entry-title a, .entry-title a")

            if not a:
                continue

            href = a.get("href")

            if not href:
                continue

            if "technews.tw" not in href:
                continue

            title = a.get_text(" ", strip=True)

            # 從列表區塊抓日期文字
            block_text = block.get_text(" ", strip=True)
            list_date = self.parse_date_from_text(block_text)

            results.append({
                "url": href,
                "title": title,
                "date": list_date,
            })

        # 如果上面抓不到，保留原本方法
        if not results:
            for a in soup.select("h1.entry-title a, h2.entry-title a, h3.entry-title a"):
                href = a.get("href")

                if not href:
                    continue

                if "technews.tw" not in href:
                    continue

                results.append({
                    "url": href,
                    "title": a.get_text(" ", strip=True),
                    "date": None,
                })

        # 去重複
        unique_results = []
        seen_urls = set()

        for item in results:
            if item["url"] in seen_urls:
                continue

            seen_urls.add(item["url"])
            unique_results.append(item)

        return unique_results

    def parse_article(self, article_url, category, list_date=None):
        html = self.fetch_html(article_url)

        if not html:
            return None

        soup = BeautifulSoup(html, "html.parser")

        title_tag = soup.select_one("h1.entry-title")
        if not title_tag:
            title_tag = soup.select_one("h1")

        title = title_tag.get_text(strip=True) if title_tag else ""

        if not title:
            return None

        date = self.parse_date(soup)

        # 如果文章內抓不到日期，就使用列表頁抓到的日期
        if not date:
            date = list_date

        content_area = soup.select_one(".entry-content")
        if not content_area:
            content_area = soup.select_one("article")

        content = ""
        if content_area:
            paragraphs = content_area.select("p")
            content = "\n".join(
                p.get_text(" ", strip=True)
                for p in paragraphs
                if p.get_text(strip=True)
            )

        content = self.clean_text(content)

        summary = content[:180] if content else ""

        return {
            "title": title,
            "category": category,
            "date": date,
            "url": article_url,
            "summary": summary,
            "content": content,
        }

    def parse_date_from_text(self, text):
        """
        從任意文字中解析日期。
        支援：
        2026-05-21
        2026/05/21
        2026 年 5 月 21 日
        """
        if not text:
            return None

        match = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", text)
        if match:
            y, m, d = match.groups()
            return datetime(int(y), int(m), int(d)).date()

        match = re.search(r"(\d{4})/(\d{1,2})/(\d{1,2})", text)
        if match:
            y, m, d = match.groups()
            return datetime(int(y), int(m), int(d)).date()

        match = re.search(r"(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日", text)
        if match:
            y, m, d = match.groups()
            return datetime(int(y), int(m), int(d)).date()

        return None

    def parse_date(self, soup):
        """
        解析 TechNews 文章日期。
        支援：
        1. time datetime
        2. meta article:published_time
        3. 中文日期格式：2026 年 5 月 21 日
        4. 一般格式：2026-05-21 / 2026/05/21
        """

        date_text = ""

        # 1. 先抓 time 標籤
        time_tag = soup.select_one("time")
        if time_tag:
            date_text = time_tag.get("datetime") or time_tag.get_text(" ", strip=True)

        # 2. 再抓 meta 發布時間
        if not date_text:
            meta_tag = soup.select_one(
                'meta[property="article:published_time"], meta[name="pubdate"], meta[name="date"]'
            )
            if meta_tag:
                date_text = meta_tag.get("content", "")

        # 3. 如果還是沒有，就從整個網頁文字找日期
        if not date_text:
            page_text = soup.get_text(" ", strip=True)
        else:
            page_text = date_text

        # 4. ISO 格式，例如 2026-05-21T10:30:00+08:00
        match = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", page_text)
        if match:
            y, m, d = match.groups()
            return datetime(int(y), int(m), int(d)).date()

        # 5. 斜線格式，例如 2026/05/21
        match = re.search(r"(\d{4})/(\d{1,2})/(\d{1,2})", page_text)
        if match:
            y, m, d = match.groups()
            return datetime(int(y), int(m), int(d)).date()

        # 6. 中文格式，例如 2026 年 5 月 21 日
        match = re.search(r"(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日", page_text)
        if match:
            y, m, d = match.groups()
            return datetime(int(y), int(m), int(d)).date()

        return None

    def clean_text(self, text):
        text = re.sub(r"\s+", " ", text)
        text = text.replace("（首圖來源：", "")
        return text.strip()