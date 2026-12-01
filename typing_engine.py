
import time
import unicodedata


class TypingEngine:

    def __init__(self, sample_text):
        self.sample_text = self.normalize_text(sample_text)

        self.start_time = None
        self.end_time = None

    # Chuẩn hóa văn bản tiếng Việt
    @staticmethod
    def normalize_text(text):
        return unicodedata.normalize("NFC", text)

    # Bắt đầu tính thời gian
    def start(self):
        self.start_time = time.monotonic()
        self.end_time = None

    # Lấy thời gian đã trôi qua
    def get_elapsed_time(self):
        if self.start_time is None:
            return 0

        end = (
            self.end_time
            if self.end_time is not None
            else time.monotonic()
        )

        return max(0, end - self.start_time)

    # Tính kết quả luyện gõ
    def calculate(self, typed_text):

        typed_text = self.normalize_text(typed_text)

        correct_chars = 0

        for index, char in enumerate(typed_text):

            if (
                index < len(self.sample_text)
                and char == self.sample_text[index]
            ):
                correct_chars += 1

        total_chars = len(typed_text)

        errors = total_chars - correct_chars

        elapsed = self.get_elapsed_time()

        # Tính WPM
        if elapsed > 0:
            wpm = correct_chars / 5 / (elapsed / 60)
        else:
            wpm = 0

        # Tính độ chính xác
        if total_chars > 0:
            accuracy = correct_chars / total_chars * 100
        else:
            accuracy = 100

        return {
            "wpm": wpm,
            "accuracy": accuracy,
            "errors": errors,
            "correct_chars": correct_chars,
            "total_chars": total_chars,
            "elapsed": elapsed
        }

    # Kết thúc bài luyện
    def finish(self, typed_text):

        if self.start_time is None:
            self.start()

        if self.end_time is None:
            self.end_time = time.monotonic()

        return self.calculate(typed_text)
