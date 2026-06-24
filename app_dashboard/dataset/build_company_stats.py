import pandas as pd
import re
from collections import defaultdict

# 讀新聞資料
df = pd.read_csv("technews_14days.csv", sep="|")

# 讀公司白名單
with open("company_whitelist.txt", "r", encoding="utf-8") as f:
    companies = [line.strip() for line in f if line.strip()]

# 統計結果
company_article_count = defaultdict(int)   # 幾篇文章提到
company_mention_count = defaultdict(int)   # 出現幾次
company_category_count = defaultdict(lambda: defaultdict(int))  # 各類別

# 逐篇新聞檢查
for _, row in df.iterrows():
    text = str(row["content"])

    # 🔥 移除 TechNews 固定尾巴內容
    text = re.sub(r'從這裡可透過《Google 新聞》追蹤 TechNews.*', '', text)

    # 移除括號來源
    text = re.sub(r'（首圖來源.*?）', '', text)

    # 移除分享貼文
    text = re.sub(r'TechNews 科技新報.*?分享的貼文', '', text)
    
    category = row["category"]

    for company in companies:

        # 英文公司 → 用嚴格比對
        if re.fullmatch(r'[A-Za-z0-9_]+', company):
            pattern = r'(?<![A-Za-z0-9])' + re.escape(company) + r'(?![A-Za-z0-9])'
            matches = re.findall(pattern, text, re.I)
        else:
            matches = re.findall(company, text)

        if matches:
            company_article_count[company] += 1
            company_mention_count[company] += len(matches)
            company_category_count[company][category] += len(matches)

# 排序（用出現次數）
sorted_companies = sorted(
    company_mention_count.items(),
    key=lambda x: x[1],
    reverse=True
)

# 顯示前10名
print("公司聲量排行榜（Top 10）：\n")
for i, (company, count) in enumerate(sorted_companies[:10], start=1):
    print(f"{i}. {company} - 出現次數: {count}，文章數: {company_article_count[company]}")

# 存成CSV（之後給Django用）
result_rows = []

for company, count in sorted_companies:
    result_rows.append({
        "company": company,
        "mentions": count,
        "articles": company_article_count[company]
    })

df_result = pd.DataFrame(result_rows)
df_result.to_csv("company_stats.csv", index=False, encoding="utf-8-sig")

print("\n已輸出 company_stats.csv")