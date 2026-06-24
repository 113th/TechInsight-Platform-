import pandas as pd
import re

df = pd.read_csv("technews_14days.csv", sep="|")

target_companies = ["Google", "TechNews"]

for company in target_companies:
    print(f"\n===== 檢查 {company} =====")

    matched_rows = []

    for _, row in df.iterrows():
        text = str(row["content"])

        if re.fullmatch(r'[A-Za-z0-9_]+', company):
            pattern = r'(?<![A-Za-z0-9])' + re.escape(company) + r'(?![A-Za-z0-9])'
            found = re.search(pattern, text, re.I)
        else:
            found = re.search(re.escape(company), text)

        if found:
            matched_rows.append({
                "title": row["title"],
                "snippet": text[max(0, found.start()-30):found.end()+30]
            })

    print(f"共找到 {len(matched_rows)} 篇")
    for i, item in enumerate(matched_rows[:5], start=1):
        print(f"\n{i}. {item['title']}")
        print(item["snippet"])