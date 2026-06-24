# ============================================
# TechInsight Django App - Dockerfile
# ============================================

# 使用 Python 3.12 slim 版本作為基底（體積小且穩定）
FROM python:3.12-slim

# 設定環境變數：不產生 .pyc、不緩衝 stdout/stderr（方便看 log）
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# 設定工作目錄
WORKDIR /app

# 安裝系統依賴（PostgreSQL client + 編譯工具）
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# 先複製 requirements.txt 並安裝套件（利用 Docker cache 加速後續 build）
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 複製專案所有程式碼進容器
COPY . .

# 收集靜態檔案（供 Gunicorn 或 Nginx 使用）
RUN python manage.py collectstatic --noinput || true

# 開放 port 8000
EXPOSE 8000

# 啟動指令：使用 Gunicorn 作為 Production WSGI Server
CMD ["gunicorn", "mysite.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "120"]
