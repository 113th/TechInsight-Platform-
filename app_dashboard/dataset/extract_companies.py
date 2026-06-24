import pandas as pd
import re
from collections import Counter

df = pd.read_csv("technews_14days.csv", sep="|")

company_counter = Counter()

company_keywords = [
    "公司", "集團", "科技", "半導體", "電子", "股份"
]

# 明顯不是公司名稱
stopwords = {
    "AI", "科技", "公司", "半導體", "電子", "集團",
    "DRAM", "NAND", "GPU", "CPU", "HBM", "SSD", "LED",
    "市場", "產品", "系統", "技術", "晶片", "產業",
    "電池", "電腦", "電鍍", "Source",
    "Ultra", "Galaxy", "Mac", "Micro",
    "FAA", "NASA",
    "IPO", "CPO", "PCB", "ABF",
    "SK", "Pro"
}

# 明顯像品牌 / 公司，可先保留
allowlist = {
    "Google", "Meta", "SpaceX", "NVIDIA", "Anthropic",
    "ASML", "YouTube", "TrendForce", "TechNews", "台積電", "盛美半導體"
}

for _, row in df.iterrows():
    tokens = str(row["tokens_v2"]).split()

    for token in tokens:
        token = token.strip()

        if len(token) < 2:
            continue

        if token in stopwords:
            continue

        # 先保留白名單
        if token in allowlist:
            company_counter[token] += 1
            continue

        # 中文：包含常見公司尾詞
        if any(kw in token for kw in company_keywords):
            company_counter[token] += 1
            continue

        # 英文公司名：首字大寫，且不能全大寫短縮寫
        if re.match(r'^[A-Z][A-Za-z0-9&.-]{1,30}$', token):
            if not re.fullmatch(r'[A-Z0-9]{2,6}', token):
                company_counter[token] += 1

print("清洗後公司名稱 TOP 30：\n")
for name, count in company_counter.most_common(30):
    print(f"{name}: {count}")