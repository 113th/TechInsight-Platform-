import psycopg2

conn = psycopg2.connect(
    dbname='userkeyword_db',
    user='userkeyword_user',
    password='pass12345',
    host='localhost',
    port='5432'
)
cur = conn.cursor()

cur.execute("""
    SELECT table_name 
    FROM information_schema.tables 
    WHERE table_schema = 'public' 
    ORDER BY table_name
""")
tables = [r[0] for r in cur.fetchall()]
print(f"Found {len(tables)} tables:")
for t in tables:
    cur.execute(f'SELECT count(*) FROM "{t}"')
    print(f"  {t}: {cur.fetchone()[0]} rows")

conn.close()
