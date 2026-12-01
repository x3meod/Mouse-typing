
import requests
import random
import re
from urllib.parse import quote


class APIManager:

    def __init__(self):
        self.api_url = "https://vi.wikipedia.org/w/api.php"

        self.headers = {
            "User-Agent": "MouseTyping/1.0 (Typing practice application)"
        }

    # Làm sạch nội dung văn bản
    def clean_text(self, text):

        text = re.sub(r"\s+", " ", text)

        return text.strip()

    # Giới hạn độ dài đoạn văn
    def limit_text(self, text, max_length=500):

        if len(text) <= max_length:
            return text

        shortened = text[:max_length]

        # Ưu tiên cắt tại cuối câu
        last_end = max(
            shortened.rfind("."),
            shortened.rfind("!"),
            shortened.rfind("?")
        )

        if last_end >= 150:
            return shortened[:last_end + 1].strip()

        # Nếu không có dấu kết thúc câu phù hợp,
        # cắt tại khoảng trắng gần nhất
        return shortened.rsplit(" ", 1)[0].strip()

    # Lấy đoạn văn ngẫu nhiên từ Wikipedia
    def get_random_paragraph(self, min_chars=200, max_chars=500):

        params = {
            "action": "query",
            "generator": "random",
            "grnnamespace": 0,
            "grnlimit": 10,
            "prop": "extracts",
            "exintro": 1,
            "explaintext": 1,
            "exchars": 800,
            "format": "json",
            "formatversion": 2
        }

        # Thử tối đa 3 lần nếu không tìm được nội dung phù hợp
        for attempt in range(3):

            response = requests.get(
                self.api_url,
                params=params,
                headers=self.headers,
                timeout=15
            )

            response.raise_for_status()

            data = response.json()

            if "error" in data:
                raise RuntimeError(
                    data["error"].get("info", "Lỗi từ Wikipedia API")
                )

            pages = data.get("query", {}).get("pages", [])

            # Chuyển thành list nếu API trả về dictionary
            if isinstance(pages, dict):
                pages = list(pages.values())

            articles = []

            for page in pages:

                title = page.get("title", "")
                raw_text = page.get("extract", "")

                paragraph = self.clean_text(raw_text)

                # Kiểm tra độ dài nội dung
                if len(paragraph) < min_chars:
                    continue

                paragraph = self.limit_text(
                    paragraph,
                    max_chars
                )

                if len(paragraph) < min_chars:
                    continue

                articles.append({
                    "title": title,
                    "text": paragraph,
                    "url": (
                        "https://vi.wikipedia.org/wiki/"
                        + quote(title.replace(" ", "_"))
                    )
                })

            if articles:
                return random.choice(articles)

        raise RuntimeError(
            "Không tìm được đoạn văn phù hợp. Hãy thử lại."
        )


# Kiểm tra API độc lập
if __name__ == "__main__":

    api = APIManager()

    try:

        article = api.get_random_paragraph()

        print("LẤY DỮ LIỆU THÀNH CÔNG!")
        print("-" * 40)

        print("Tên bài viết:", article["title"])
        print("Số ký tự:", len(article["text"]))
        print("\nNội dung:")
        print(article["text"])

        print("\nNguồn:", article["url"])

    except requests.exceptions.RequestException as e:

        print("Lỗi kết nối API:", e)

    except Exception as e:

        print("Lỗi:", e)
