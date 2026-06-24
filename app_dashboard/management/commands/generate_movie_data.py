import random
from datetime import datetime, timedelta
from django.core.management.base import BaseCommand
from faker import Faker
from app_dashboard.models import MovieReview

class Command(BaseCommand):
    help = 'Generate mock movie reviews for the Term Project'

    def handle(self, *args, **kwargs):
        fake = Faker("zh_TW")
        
        # Clear existing data
        MovieReview.objects.all().delete()
        self.stdout.write("Cleared old movie reviews.")

        # 定義電影與在不同平台的屬性
        # (電影名稱, PTT星級權重, IMDb星級權重)
        # 星級權重格式: [1星, 2星, 3星, 4星, 5星] 的機率分佈
        movies_config = [
            {
                "name": "腦筋急轉彎2 (Inside Out 2)",
                "PTT": [1, 2, 8, 30, 59],  # PTT 極度好評
                "IMDb": [1, 2, 5, 20, 72],  # IMDb 神作評價
                "PTT_comments": {
                    "positive": ["阿焦太真實了吧！", "皮克斯重返榮耀", "哭爆，大推", "神作不解釋", "大人看更感觸", "新情緒角色設計很棒"],
                    "neutral": ["還行，沒有第一集神", "有點套路", "阿焦太煩了有點受不了"],
                    "negative": ["太說教了", "沒感覺", "睡著了"]
                },
                "IMDb_comments": {
                    "positive": ["Masterpiece!", "Pixar is back.", "Anxiety is so relatable.", "Best animated movie of the year."],
                    "neutral": ["Good, but the original was better.", "A bit repetitive."],
                    "negative": ["Overrated.", "Boring.", "Just a cash grab."]
                }
            },
            {
                "name": "九龍城寨之圍城 (Twilight of the Warriors: Walled In)",
                "PTT": [2, 3, 10, 45, 40],  # PTT 極度好評 (武打神作)
                "IMDb": [5, 10, 30, 40, 15],  # IMDb 評價普通偏上
                "PTT_comments": {
                    "positive": ["武打戲超爽！", "近十年最棒香港動作片", "城寨還原度超高", "古天樂超帥", "林峯演得很好"],
                    "neutral": ["劇情有點老套", "後面打戲有點太誇張", "就爽片"],
                    "negative": ["反派太免洗", "不懂哪裡好看", "過譽了"]
                },
                "IMDb_comments": {
                    "positive": ["Amazing action choreography.", "Great set design.", "A solid martial arts film."],
                    "neutral": ["Story is cliché.", "Action is good but too much CGI at the end.", "Average action flick."],
                    "negative": ["Too violent.", "Nonsense plot.", "Forgettable."]
                }
            },
            {
                "name": "蜘蛛夫人 (Madame Web)",
                "PTT": [60, 25, 10, 3, 2],  # PTT 極度負評
                "IMDb": [40, 30, 20, 8, 2],  # IMDb 負評
                "PTT_comments": {
                    "positive": ["其實沒那麼難看啦", "女主角很正", "當喜劇看還行"],
                    "neutral": ["就...索尼正常發揮", "電視上播加減看", "不用去電影院看"],
                    "negative": ["今年最爛", "劇情超水", "對話超尷尬", "漫威最慘烈的一部", "浪費我的電影票錢", "反派像白痴"]
                },
                "IMDb_comments": {
                    "positive": ["Dakota Johnson is great.", "It's a fun B-movie.", "Not as bad as people say."],
                    "neutral": ["Just another superhero movie.", "Forgettable.", "A mess but entertaining."],
                    "negative": ["Sony's worst Marvel movie.", "Terrible script and editing.", "Waste of time."]
                }
            }
        ]

        total_reviews = 0
        start_date = datetime.now() - timedelta(days=30) # 生成過去 30 天的資料

        for config in movies_config:
            movie_name = config["name"]
            
            for platform in ["PTT", "IMDb"]:
                weights = config[platform]
                comments_pool = config[f"{platform}_comments"]
                
                # 每個平台生成 200 到 300 篇評論
                num_reviews = random.randint(200, 300)
                
                for _ in range(num_reviews):
                    # 隨機決定星級 (根據權重)
                    rating = random.choices([1, 2, 3, 4, 5], weights=weights)[0]
                    
                    # 根據星級決定情緒與評論內容
                    if rating >= 4:
                        sentiment = "positive"
                        content = random.choice(comments_pool["positive"])
                    elif rating == 3:
                        sentiment = "neutral"
                        content = random.choice(comments_pool["neutral"])
                    else:
                        sentiment = "negative"
                        content = random.choice(comments_pool["negative"])
                        
                    # 加入一點 Faker 的假字讓評論看起來長一點 (只有部分機率加)
                    if random.random() > 0.5:
                        if platform == "PTT":
                            content += " " + fake.sentence(nb_words=5)
                        else:
                            content += " " + fake.text(max_nb_chars=40)

                    # 隨機日期 (過去 30 天內)
                    random_days_ago = random.randint(0, 30)
                    review_date = start_date + timedelta(days=random_days_ago)

                    MovieReview.objects.create(
                        movie_name=movie_name,
                        platform=platform,
                        rating=rating,
                        content=content,
                        sentiment=sentiment,
                        date=review_date.date()
                    )
                    total_reviews += 1

        self.stdout.write(self.style.SUCCESS(f"Successfully generated {total_reviews} movie reviews!"))
