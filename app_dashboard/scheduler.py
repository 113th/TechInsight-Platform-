"""
APScheduler 排程器：每天自動執行 daily_crawl

在 Django 啟動時自動註冊排程任務。
"""

import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from django.core.management import call_command

logger = logging.getLogger(__name__)

# 全域排程器實例
scheduler = None


def run_daily_crawl():
    """排程器呼叫的函式，執行 daily_crawl command"""
    logger.info("[排程] 開始執行每日自動爬取...")
    try:
        call_command("daily_crawl", days=1, pages=5)
        logger.info("[排程] 每日自動爬取完成")
    except Exception as e:
        logger.error(f"[排程] 每日自動爬取失敗: {e}")


def start_scheduler():
    """啟動 APScheduler 背景排程器"""
    global scheduler

    if scheduler is not None:
        return  # 已經啟動過了

    scheduler = BackgroundScheduler()

    # 每天凌晨 3:00 執行
    scheduler.add_job(
        run_daily_crawl,
        trigger=CronTrigger(hour=3, minute=0),
        id="daily_crawl_job",
        name="每日自動爬取 TechNews",
        replace_existing=True,
    )

    scheduler.start()
    logger.info("[排程] APScheduler 已啟動，每天 03:00 自動爬取")

    # 印出下次執行時間
    job = scheduler.get_job("daily_crawl_job")
    if job:
        logger.info(f"[排程] 下次執行時間: {job.next_run_time}")
