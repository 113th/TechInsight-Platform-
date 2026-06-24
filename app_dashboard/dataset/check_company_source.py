import pandas as pd

df = pd.read_csv("technews_14days.csv", sep="|")

print("欄位名稱:")
print(df.columns.tolist())

print("\n總筆數:", len(df))

print("\n前3筆 title:")
for i, title in enumerate(df["title"].head(3), start=1):
    print(f"{i}. {title}")

print("\n前1筆 content 前300字:")
print(str(df["content"].iloc[0])[:300])