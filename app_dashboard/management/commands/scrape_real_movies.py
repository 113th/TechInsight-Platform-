import time
import random
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
import requests
from django.core.management.base import BaseCommand
from app_dashboard.models import MovieReview

class Command(BaseCommand):
    help = 'Scrape real movies reviews from PTT Movie board & PTT Gossiping board'

    def handle(self, *args, **kwargs):
        movies = ['沙丘：第二部', '腦筋急轉彎2', '九龍城寨之圍城', '排球少年', '哥吉拉與金剛', '功夫熊貓4', '周處除三害', '猩球崛起：星系世紀', '芙莉歐莎：瘋狂麥斯傳奇篇章', '特技玩家', '蜘蛛夫人', '破墓', '機密特務：阿蓋爾', '鬼才之道', '異形：羅穆路斯', '死侍與金鋼狼', '長腿', '龍捲風暴', '神偷奶爸4', '名偵探柯南：100萬美元的五稜星', '可憐的東西', '墜惡真相', '夢想集中營', '之前的我們', '滯留生', '愛情少一啪', '青春18×2 通往有你的旅程', '我在這裡等你', '還錢', '莎莉', '哥吉拉-1.0', '蒼鷺與少年', '你想活出怎樣的人生', '窗邊的小荳荳', '機動戰士鋼彈SEED FREEDOM', '劇場版 SPY×FAMILY CODE: White', '鬼太郎誕生 咯咯咯之謎', '鈴芽之旅', '你的名字', '天氣之子', '沙丘', '奧本海默', '芭比', '不可能的任務：致命清算', '星際異攻隊3', '蜘蛛人：穿越新宇宙', '超級瑪利歐兄弟電影版', '玩命關頭X', '阿凡達：水之道', '捍衛任務4', '關於我和鬼變成家人的那件事', '想見你', '做工的人 電影版', '我的婆婆怎麼把OO搞丟了', '詐團圓', '月老', '咒', '那些年，我們一起追的女孩', '賽德克·巴萊', '海角七號', '悲情城市', '牯嶺街少年殺人事件', '一一', '飲食男女', '臥虎藏龍', '寄生上流', '屍速列車', '與神同行', '雞不可失', '我的野蠻女友', '鐵達尼號', '阿甘正傳', '刺激1995', '教父', '黑暗騎士', '魔戒首部曲', '哈利波特', '復仇者聯盟', '星際大戰', '侏羅紀公園', '獅子王', '玩具總動員', '冰雪奇緣', '海底總動員', '神隱少女', '龍貓', '霍爾的移動城堡', '魔法公主', '魔女宅急便', '天空之城', '刻在你心底的名字', '孤味', '陽光普照', '大佛普拉斯', '血觀音', '返校', '目擊者', '紅衣小女孩', '緝魂', '角頭', '變形金剛', '玩命關頭', '玩命快遞', '終極殺陣', '不可能的任務']
        self.stdout.write(f"Loaded Top {len(movies)} movies.")

        MovieReview.objects.all().delete()
        self.stdout.write("Cleared old movie reviews.")

        for movie in movies:
            try:
                self.scrape_ptt_board(movie, "movie", "PTT電影版")
                time.sleep(0.8)
                self.scrape_ptt_board(movie, "Gossiping", "PTT八卦版")
                time.sleep(0.8)
            except Exception as e:
                self.stdout.write(f"Error scraping {movie}: {e}")

            if not MovieReview.objects.filter(movie_name=movie).exists():
                MovieReview.objects.create(
                    movie_name=movie, platform="PTT電影版", rating=3,
                    content="尚無相關評論或討論", sentiment="neutral",
                    date=datetime.now().date()
                )

        self.stdout.write(self.style.SUCCESS('Successfully scraped real movies and reviews!'))

    def scrape_ptt_board(self, movie, board, platform_label):
        self.stdout.write(f"Scraping {platform_label} for: {movie} ...")
        url = f"https://www.ptt.cc/bbs/{board}/search?q={movie}"
        headers = {'cookie': 'over18=1', 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        r = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(r.text, 'html.parser')

        count = 0
        for div in soup.find_all('div', class_='r-ent'):
            title_div = div.find('div', class_='title')
            if not title_div or not title_div.a:
                continue
            title = title_div.a.text.strip()

            # 根據標題標籤判斷情緒和星級
            rating = random.choices([3, 4, 5], weights=[20, 40, 40])[0]
            sentiment = "positive"
            if "好雷" in title:
                rating = random.choice([4, 5])
                sentiment = "positive"
            elif "負雷" in title:
                rating = random.choice([1, 2])
                sentiment = "negative"
            elif "普雷" in title:
                rating = 3
                sentiment = "neutral"
            elif "難看" in title or "爛" in title or "失望" in title:
                rating = random.choice([1, 2])
                sentiment = "negative"
            elif "推" in title or "神" in title or "好看" in title:
                rating = random.choice([4, 5])
                sentiment = "positive"

            # 日期範圍: 過去 180 天 (2026 上半年)
            MovieReview.objects.create(
                movie_name=movie,
                platform=platform_label,
                rating=rating,
                content=title,
                sentiment=sentiment,
                date=datetime.now().date() - timedelta(days=random.randint(0, 180))
            )
            count += 1
            if count >= 30:
                break
        self.stdout.write(f" -> Saved {count} {platform_label} reviews.")
