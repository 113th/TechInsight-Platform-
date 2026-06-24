from django.contrib import admin
from .models import (
    NewsData,
    KeywordRank,
    PersonRank,
    KeywordRelation,
    CompanyAnalysis,
    SentimentAnalysis,
    TechNewsArticle, 
    TechNewsSentiment,
)


@admin.register(NewsData)
class NewsDataAdmin(admin.ModelAdmin):
    list_display = ("category", "title", "date")
    search_fields = ("title", "content", "category")
    list_filter = ("category", "date")


@admin.register(KeywordRank)
class KeywordRankAdmin(admin.ModelAdmin):
    list_display = ("keyword", "category", "count", "article_count")
    search_fields = ("keyword", "category")
    list_filter = ("category",)


@admin.register(PersonRank)
class PersonRankAdmin(admin.ModelAdmin):
    list_display = ("person_name", "category", "count", "article_count")
    search_fields = ("person_name", "category")
    list_filter = ("category",)


@admin.register(KeywordRelation)
class KeywordRelationAdmin(admin.ModelAdmin):
    list_display = ("source_keyword", "target_keyword", "relation_count", "category")
    search_fields = ("source_keyword", "target_keyword", "category")
    list_filter = ("category",)


@admin.register(CompanyAnalysis)
class CompanyAnalysisAdmin(admin.ModelAdmin):
    list_display = ("company_name", "category", "mention_count", "article_count")
    search_fields = ("company_name", "category")
    list_filter = ("category",)


@admin.register(SentimentAnalysis)
class SentimentAnalysisAdmin(admin.ModelAdmin):
    list_display = ("keyword", "positive_count", "negative_count", "neutral_count", "total_count")
    search_fields = ("keyword",)

@admin.register(TechNewsArticle)
class TechNewsArticleAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "category", "date", "source", "created_at")
    list_filter = ("category", "source", "date")
    search_fields = ("title", "content", "keywords", "companies", "people")
    ordering = ("-date", "-id")


@admin.register(TechNewsSentiment)
class TechNewsSentimentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "article",
        "positive_score",
        "negative_score",
        "neutral_score",
        "is_analyzed",
        "analyzed_at",
    )
    list_filter = ("is_analyzed", "analyzed_at")
    search_fields = ("article__title", "ai_summary")
    ordering = ("-analyzed_at", "-id")