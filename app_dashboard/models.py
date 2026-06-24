from django.db import models


class NewsData(models.Model):
    item_id = models.CharField(max_length=255, primary_key=True)
    date = models.DateField()
    category = models.CharField(max_length=255)
    title = models.TextField()
    content = models.TextField()
    sentiment = models.FloatField(null=True, blank=True)
    top_key_freq = models.TextField(null=True, blank=True)
    tokens = models.TextField(null=True, blank=True)
    tokens_v2 = models.TextField(null=True, blank=True)
    entities = models.TextField(null=True, blank=True)
    token_pos = models.TextField(null=True, blank=True)
    link = models.URLField(null=True, blank=True)
    photo_link = models.URLField(null=True, blank=True)

    class Meta:
        db_table = "app_user_keyword_db_newsdata"
        managed = False

    def __str__(self):
        return f"{self.date}: {self.title}"
    
class KeywordRank(models.Model):
    keyword = models.CharField(max_length=100)
    category = models.CharField(max_length=100, blank=True, null=True)
    count = models.IntegerField(default=0)
    article_count = models.IntegerField(default=0)

    class Meta:
        db_table = "keyword_rank"

    def __str__(self):
        return f"{self.keyword}: {self.count}"


class PersonRank(models.Model):
    person_name = models.CharField(max_length=100)
    category = models.CharField(max_length=100, blank=True, null=True)
    count = models.IntegerField(default=0)
    article_count = models.IntegerField(default=0)

    class Meta:
        db_table = "person_rank"

    def __str__(self):
        return f"{self.person_name}: {self.count}"


class KeywordRelation(models.Model):
    source_keyword = models.CharField(max_length=100)
    target_keyword = models.CharField(max_length=100)
    relation_count = models.IntegerField(default=0)
    category = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        db_table = "keyword_relation"

    def __str__(self):
        return f"{self.source_keyword} - {self.target_keyword}: {self.relation_count}"


class CompanyAnalysis(models.Model):
    company_name = models.CharField(max_length=100)
    category = models.CharField(max_length=100, blank=True, null=True)
    mention_count = models.IntegerField(default=0)
    article_count = models.IntegerField(default=0)

    class Meta:
        db_table = "company_analysis"

    def __str__(self):
        return f"{self.company_name}: {self.mention_count}"


class SentimentAnalysis(models.Model):
    keyword = models.CharField(max_length=100)
    positive_count = models.IntegerField(default=0)
    negative_count = models.IntegerField(default=0)
    neutral_count = models.IntegerField(default=0)
    total_count = models.IntegerField(default=0)

    class Meta:
        db_table = "sentiment_analysis"

    def __str__(self):
        return f"{self.keyword}: positive={self.positive_count}, negative={self.negative_count}, neutral={self.neutral_count}"


class TechNewsArticle(models.Model):
    CATEGORY_CHOICES = [
        ("全部", "全部"),
        ("半導體", "半導體"),
        ("網路", "網路"),
        ("智慧手機", "智慧手機"),
        ("零組件", "零組件"),
        ("財經", "財經"),
        ("尖端科技", "尖端科技"),
    ]

    title = models.CharField(max_length=300)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default="全部")
    date = models.DateField(null=True, blank=True)
    url = models.URLField(unique=True)
    summary = models.TextField(blank=True, null=True)
    content = models.TextField(blank=True, null=True)
    source = models.CharField(max_length=50, default="TechNews")

    # AI 抽出的關鍵字、人名、公司名稱，之後搜尋會用到
    keywords = models.TextField(blank=True, null=True)
    companies = models.TextField(blank=True, null=True)
    people = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "technews_article"
        ordering = ["-date", "-id"]

    def __str__(self):
        return self.title


class TechNewsSentiment(models.Model):
    article = models.OneToOneField(
        TechNewsArticle,
        on_delete=models.CASCADE,
        related_name="sentiment"
    )

    # 新聞本身情緒分數
    positive_score = models.FloatField(default=0)
    negative_score = models.FloatField(default=0)
    neutral_score = models.FloatField(default=0)

    # AI 推估的網友留言情緒
    cheer_up = models.FloatField(default=0)       # 打氣
    happy = models.FloatField(default=0)          # 開心
    mixed = models.FloatField(default=0)          # 五味雜陳
    dumbfounded = models.FloatField(default=0)    # 傻眼
    angry = models.FloatField(default=0)          # 生氣
    sad = models.FloatField(default=0)            # 悲傷

    ai_summary = models.TextField(blank=True, null=True)
    is_analyzed = models.BooleanField(default=False)
    analyzed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "technews_sentiment"

    def __str__(self):
        return f"{self.article.title} 的情緒分析"


class CrawlLog(models.Model):
    """每次爬取的記錄"""
    STATUS_CHOICES = [
        ("running", "執行中"),
        ("success", "成功"),
        ("failed", "失敗"),
    ]

    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    articles_created = models.IntegerField(default=0)
    articles_updated = models.IntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="running")
    log_message = models.TextField(blank=True)

    class Meta:
        db_table = "crawl_log"
        ordering = ["-started_at"]

    def __str__(self):
        return f"{self.started_at.strftime('%Y-%m-%d %H:%M:%S')} - {self.status}"

    @property
    def duration_display(self):
        """顯示執行時間"""
        if not self.finished_at or not self.started_at:
            return "進行中..."
        delta = self.finished_at - self.started_at
        total_seconds = int(delta.total_seconds())
        if total_seconds < 60:
            return f"{total_seconds} 秒"
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        return f"{minutes} 分 {seconds} 秒"

class MovieReview(models.Model):
    """
    電影評論資料庫：用於期末專題（娛樂電影口碑分析），
    模擬同一部電影在不同平台（如 PTT、IMDb）的評論與星級。
    """
    movie_name = models.CharField(max_length=100, verbose_name="電影名稱")
    platform = models.CharField(max_length=50, verbose_name="來源平台")
    rating = models.IntegerField(verbose_name="星級評分 (1-5)")
    content = models.TextField(verbose_name="評論內容")
    sentiment = models.CharField(max_length=20, verbose_name="情緒 (positive/negative/neutral)")
    date = models.DateField(verbose_name="評論日期")

    def __str__(self):
        return f"[{self.platform}] {self.movie_name} - {self.rating}星"