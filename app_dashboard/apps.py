from django.apps import AppConfig


class AppDashboardConfig(AppConfig):
    name = 'app_dashboard'

    def ready(self):
        """Django 啟動後自動啟動排程器"""
        import os

        import sys
        
        # Check if we are running a server command (runserver, gunicorn, etc)
        # Avoid starting scheduler during makemigrations, migrate, etc.
        is_server = False
        if 'runserver' in sys.argv:
            if os.environ.get("RUN_MAIN") == "true":
                is_server = True
        elif 'gunicorn' in sys.argv[0] or any('gunicorn' in arg for arg in sys.argv):
            is_server = True

        if is_server or os.environ.get("RUN_MAIN") == "true":
            try:
                from app_dashboard.scheduler import start_scheduler
                start_scheduler()
            except Exception as e:
                print(f"Failed to start scheduler: {e}")
