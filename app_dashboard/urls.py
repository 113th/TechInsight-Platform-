from django.urls import path
from . import views

app_name = "app_dashboard"

urlpatterns = [
    path('', views.welcome, name='welcome'),
    path('top-keyword/', views.top_keyword, name='top_keyword'),
    path('top-person/', views.top_person, name='top_person'),
    path('user-keyword/', views.user_keyword, name='user_keyword'),
    path('keyword-relation/', views.keyword_relation, name='keyword_relation'),
    path('midterm-analysis/', views.midterm_analysis, name='midterm_analysis'),

    path('api_get_top_userkey/', views.api_get_top_userkey, name='api_get_top_userkey'),
    path('api_get_userkey_associate/', views.api_get_userkey_associate, name='api_get_userkey_associate'),
    path('company-analysis/', views.company_analysis, name='company_analysis'),
    
    path('user-keyword-sentiment/', views.user_keyword_sentiment, name='user_keyword_sentiment'),
    path('company-pk/', views.company_pk, name='company_pk'),

    path("userkeyword_db/", views.userkeyword_db, name="userkeyword_db"),
    path("api_get_userkey_data/", views.api_get_userkey_data, name="api_get_userkey_data"),

    path("db/keywords/", views.db_keyword_rank, name="db_keyword_rank"),
    path("db/persons/", views.db_person_rank, name="db_person_rank"),
    path("db/relations/", views.db_keyword_relation, name="db_keyword_relation"),
    path("db/companies/", views.db_company_analysis, name="db_company_analysis"),
    path("db/sentiments/", views.db_sentiment_analysis, name="db_sentiment_analysis"),

    path("llm-report/", views.llm_report, name="llm_report"),
    path("api/llm-report/", views.api_get_llm_report, name="api_get_llm_report"),
    path("correlation-analysis/", views.correlation_analysis, name="correlation_analysis"),
    path("api/correlation-analysis/", views.api_get_correlation_analysis, name="api_get_correlation_analysis"),
    path("technews-comment-sentiment/", views.technews_comment_sentiment, name="technews_comment_sentiment"),
    path("api/analyze-sentiment/", views.api_analyze_article_sentiment, name="api_analyze_article_sentiment"),

    # 爬取狀態 & 手動觸發
    path("crawl-status/", views.crawl_status, name="crawl_status"),
    path("api/trigger-crawl/", views.api_trigger_crawl, name="api_trigger_crawl"),

    # W14 Agentic AI
    path("agent-chat/", views.agent_chat_page, name="agent_chat_page"),
    path("agent-api/", views.agent_api, name="agent_api"),
    
    # W18 Term Project: Movie Analysis
    path("movie-analysis/", views.movie_analysis, name="movie_analysis"),
    path("api/analyze-movie/", views.api_analyze_movie_reviews, name="api_analyze_movie_reviews"),
    path("project-intro/", views.project_intro, name="project_intro"),
]