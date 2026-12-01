from typing_engine import TypingEngine
from api_manager import APIManager
from database_manager import DatabaseManager

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
import threading
import queue


class MouseTypingApp(tk.Tk):

    def __init__(self):
        super().__init__()

        self.title("Mouse Typing")
        self.geometry("900x600")
        self.resizable(False, False)
        self.configure(bg="#F4F6FA")

        # Khởi tạo các module quản lý
        self.api_manager = APIManager()
        self.db_manager = DatabaseManager()

        # Hàng đợi nhận dữ liệu API từ luồng nền
        self.api_queue = queue.Queue()
        self.api_loading = False

        # Thông tin người dùng hiện tại
        username = simpledialog.askstring(
            "Mouse Typing",
            "Nhập tên người dùng:",
            parent=self
        )
        username = username.strip() if username and username.strip() else "Guest"
        self.current_user = self.db_manager.add_or_get_user(username)

        # Quản lý đồng hồ
        self.timer_job = None
        self.timer_generation = 0
        self.test_started = False
        self.time_left = 60

        # Khởi tạo giao diện
        self.setup_ui()

    # ==============================
    # GIAO DIỆN CHÍNH
    # ==============================

    def setup_ui(self):
        self.main_frame = tk.Frame(self, bg="#F4F6FA")
        self.main_frame.pack(fill="both", expand=True)
        self.show_home_screen()

    def clear_screen(self):
        # Dừng bộ đếm khi chuyển màn hình
        self.test_started = False
        self.timer_generation += 1

        if self.timer_job is not None:
            try:
                self.after_cancel(self.timer_job)
            except tk.TclError:
                pass
            self.timer_job = None

        for widget in self.main_frame.winfo_children():
            widget.destroy()

    # ==============================
    # MÀN HÌNH TRANG CHỦ
    # ==============================

    def show_home_screen(self):
        self.clear_screen()

        title = tk.Label(
            self.main_frame,
            text="MOUSE TYPING",
            font=("Arial", 30, "bold"),
            bg="#F4F6FA",
            fg="#2563EB"
        )
        title.pack(pady=(28, 12))

        subtitle = tk.Label(
            self.main_frame,
            text=f"Xin chào, {self.current_user['username']}! Luyện tập tốc độ đánh máy của bạn.",
            font=("Arial", 13),
            bg="#F4F6FA",
            fg="#555555"
        )
        subtitle.pack(pady=5)

        buttons = [
            ("Luyện gõ", self.show_typing_screen),
            ("Chơi từ cơ sở dữ liệu", self.play_from_database),
            ("Lấy bài luyện từ API", self.play_from_api),
            ("Quản lý người dùng", self.show_user_screen),
            ("Bảng xếp hạng", self.show_leaderboard),
            ("Thoát", self.exit_app)
        ]

        for text, command in buttons:
            tk.Button(
                self.main_frame,
                text=text,
                font=("Arial", 12),
                width=27,
                height=2,
                bg="#2563EB",
                fg="white",
                activebackground="#1D4ED8",
                activeforeground="white",
                relief="flat",
                command=command
            ).pack(pady=5)

    # ==============================
    # MÀN HÌNH LUYỆN GÕ TRỰC TIẾP
    # ==============================

    def show_typing_screen(
        self,
        article_text=None,
        article_title="Bài luyện mẫu",
        source="manual",
        passage_id=None,
        result_source_type=None
    ):
        self.clear_screen()

        tk.Label(
            self.main_frame,
            text="TYPING TEST",
            font=("Arial", 25, "bold"),
            bg="#F4F6FA",
            fg="#2563EB"
        ).pack(pady=(15, 5))

        self.timer_label = tk.Label(
            self.main_frame,
            text="60",
            font=("Arial", 30, "bold"),
            bg="#F4F6FA",
            fg="#DC2626"
        )
        self.timer_label.pack(pady=5)

        if article_text is None:
            article_text = (
                "Công nghệ đang thay đổi cuộc sống của con người từng ngày. "
                "Việc học tập và rèn luyện kỹ năng là điều vô cùng quan trọng."
            )

        # Chuẩn hóa nội dung tiếng Việt
        self.typing_engine = TypingEngine(article_text)
        self.sample_text = self.typing_engine.sample_text
        self.typed_text = ""
        self.time_left = 60
        self.test_started = False
        self.timer_job = None
        self.result_saved = False

        # Lưu hoặc sử dụng lại đoạn văn trong SQLite
        try:
            if passage_id is None:
                self.current_passage_id = self.db_manager.add_passage(
                    title=article_title,
                    content=self.sample_text,
                    source=source,
                    language="vi",
                    difficulty="medium"
                )
            else:
                self.current_passage_id = passage_id

            self.current_result_source = result_source_type or source

        except Exception as error:
            self.current_passage_id = None
            self.current_result_source = result_source_type or source
            messagebox.showwarning(
                "Database",
                f"Không lưu được đoạn văn vào SQLite:\n{error}"
            )

        instruction = tk.Label(
            self.main_frame,
            text="Gõ trực tiếp trên đoạn văn. Đồng hồ tự chạy khi bạn nhập ký tự đầu tiên.",
            font=("Arial", 10),
            bg="#F4F6FA",
            fg="#555555",
            wraplength=820
        )
        instruction.pack(pady=(4, 8))

        self.typing_area = tk.Text(
            self.main_frame,
            height=10,
            width=82,
            font=("Arial", 15),
            wrap="word",
            padx=16,
            pady=14,
            relief="flat",
            bd=0,
            bg="white",
            fg="#222222",
            insertwidth=2,
            cursor="xterm",
            undo=False
        )
        self.typing_area.pack(padx=35, pady=8, fill="x")

        self.typing_area.tag_configure("correct", foreground="#16A34A")
        self.typing_area.tag_configure(
            "wrong", foreground="#DC2626", underline=True
        )
        self.typing_area.tag_configure(
            "current", foreground="#2563EB", background="#DBEAFE"
        )
        self.typing_area.tag_configure("pending", foreground="#9CA3AF")

        self.render_typing_text()

        # KeyPress kiểm soát phím; KeyRelease đọc nội dung sau khi Tk/IME xử lý.
        self.typing_area.bind("<KeyPress>", self.on_typing_key_press)
        self.typing_area.bind("<KeyRelease>", self.on_typing_key_release)
        self.typing_area.bind("<Button-1>", self.keep_typing_cursor)
        self.typing_area.bind("<<Paste>>", lambda event: "break")
        self.typing_area.bind("<<Cut>>", lambda event: "break")

        self.result_label = tk.Label(
            self.main_frame,
            text="WPM: 0 | Accuracy: 100% | Errors: 0",
            font=("Arial", 14, "bold"),
            bg="#F4F6FA"
        )
        self.result_label.pack(pady=8)

        tk.Button(
            self.main_frame,
            text="Quay lại",
            font=("Arial", 11),
            command=self.show_home_screen
        ).pack(pady=6)

        self.typing_area.focus_set()

    # ==============================
    # HIỂN THỊ TRẠNG THÁI KÝ TỰ
    # ==============================

    def render_typing_text(self):
        """Vẽ lại đoạn văn: phần đã gõ, ký tự hiện tại và phần còn lại."""
        if not hasattr(self, "typing_area"):
            return

        self.typing_area.delete("1.0", "end")
        typed_length = len(self.typed_text)

        for index, char in enumerate(self.typed_text):
            if index < len(self.sample_text) and char == self.sample_text[index]:
                tag = "correct"
            else:
                tag = "wrong"
            self.typing_area.insert("end", char, tag)

        remaining_text = self.sample_text[typed_length:]
        if remaining_text:
            self.typing_area.insert("end", remaining_text[0], "current")
            if len(remaining_text) > 1:
                self.typing_area.insert("end", remaining_text[1:], "pending")

        self.typing_area.mark_set(
            "insert",
            f"1.0 + {typed_length} chars"
        )
        self.typing_area.see("insert")

    def get_cursor_offset(self):
        """Trả về vị trí con trỏ tính từ đầu đoạn văn."""
        count = self.typing_area.count("1.0", "insert", "chars")
        return count[0] if count else 0

    def keep_typing_cursor(self, event=None):
        self.typing_area.focus_set()
        self.typing_area.mark_set(
            "insert",
            f"1.0 + {len(self.typed_text)} chars"
        )
        return "break"

    # ==============================
    # XỬ LÝ BÀN PHÍM
    # ==============================

    def on_typing_key_press(self, event=None):
        blocked_keys = {
            "Left", "Right", "Up", "Down", "Home", "End",
            "Prior", "Next", "Delete", "Return", "KP_Enter", "Tab"
        }
        if event.keysym in blocked_keys:
            return "break"

        # Chặn Ctrl+A / Ctrl+V / Ctrl+X
        if event.state & 0x4 and event.keysym.lower() in {"a", "v", "x"}:
            return "break"

        if event.keysym == "BackSpace" and self.get_cursor_offset() <= 0:
            return "break"

        if (
            event.char
            and event.char.isprintable()
            and len(self.typed_text) >= len(self.sample_text)
        ):
            return "break"

        return None

    def on_typing_key_release(self, event=None):
        if not self.typing_area.winfo_exists() or not self.test_started and self.time_left <= 0:
            return

        current_content = self.typing_area.get("1.0", "end-1c")
        cursor_offset = self.get_cursor_offset()
        typed_part = current_content[:cursor_offset]
        typed_part = TypingEngine.normalize_text(typed_part)
        self.typed_text = typed_part[:len(self.sample_text)]

        if self.typed_text and not self.test_started:
            self.start_test()

        self.render_typing_text()

        result = self.typing_engine.calculate(self.typed_text)
        displayed_wpm = result["wpm"] if result["elapsed"] >= 1 else 0

        self.result_label.config(
            text=(
                f"WPM: {displayed_wpm:.1f} | "
                f"Accuracy: {result['accuracy']:.1f}% | "
                f"Errors: {result['errors']}"
            )
        )

        if self.typed_text == self.sample_text and self.test_started:
            self.finish_test()

    # ==============================
    # ĐỒNG HỒ VÀ KẾT QUẢ
    # ==============================

    def start_test(self):
        if self.test_started:
            return

        self.test_started = True
        self.timer_generation += 1
        current_generation = self.timer_generation
        self.typing_engine.start()
        self.countdown(current_generation)

    def countdown(self, generation):
        if generation != self.timer_generation or not self.test_started:
            return

        if not self.timer_label.winfo_exists():
            return

        self.timer_job = None
        self.timer_label.config(text=str(self.time_left))

        if self.time_left > 0:
            self.time_left -= 1
            self.timer_job = self.after(
                1000,
                lambda: self.countdown(generation)
            )
        else:
            self.finish_test()

    def save_current_result(self, result):
        """Lưu kết quả một lần cho lượt luyện hiện tại."""
        if self.result_saved:
            return

        if not self.current_user:
            raise RuntimeError("Chưa có người dùng hiện tại.")

        self.db_manager.save_result(
            user_id=self.current_user["id"],
            passage_id=self.current_passage_id,
            wpm=result["wpm"],
            accuracy=result["accuracy"],
            errors=result["errors"],
            duration=max(0, int(round(result["elapsed"]))),
            source_type=self.current_result_source
        )
        self.result_saved = True
        print("Đã lưu kết quả luyện gõ vào SQLite!")

    def finish_test(self):
        if not self.test_started:
            return

        result = self.typing_engine.finish(self.typed_text)
        self.test_started = False
        self.timer_generation += 1

        if self.timer_job is not None:
            try:
                self.after_cancel(self.timer_job)
            except tk.TclError:
                pass
            self.timer_job = None

        self.typing_area.config(state="disabled")

        self.result_label.config(
            text=(
                f"WPM: {result['wpm']:.1f} | "
                f"Accuracy: {result['accuracy']:.1f}% | "
                f"Errors: {result['errors']}"
            )
        )

        try:
            self.save_current_result(result)
        except Exception as error:
            messagebox.showerror(
                "Lỗi Database",
                f"Không thể lưu kết quả vào SQLite:\n{error}"
            )

        messagebox.showinfo(
            "Hoàn thành",
            "Bạn đã hoàn thành bài kiểm tra!"
        )

    # ==============================
    # CHƠI TỪ DATABASE
    # ==============================

    def play_from_database(self):
        try:
            passage = self.db_manager.get_random_passage(
                language="vi",
                difficulty="medium"
            )
        except Exception as error:
            messagebox.showerror(
                "Database",
                f"Không thể đọc dữ liệu SQLite:\n{error}"
            )
            return

        if passage is None:
            messagebox.showinfo(
                "Chưa có bài luyện",
                "Cơ sở dữ liệu chưa có đoạn văn nào.\n"
                "Hãy luyện một bài mẫu hoặc lấy bài từ API trước nhé."
            )
            return

        self.show_typing_screen(
            article_text=passage["content"],
            article_title=passage["title"],
            source=passage["source"],
            passage_id=passage["id"],
            result_source_type="database"
        )

    # ==============================
    # LẤY BÀI TỪ API
    # ==============================

    def play_from_api(self):
        if self.api_loading:
            return

        self.api_loading = True
        self.clear_screen()

        tk.Label(
            self.main_frame,
            text="ĐANG TẢI DỮ LIỆU...",
            font=("Arial", 22, "bold"),
            bg="#F4F6FA",
            fg="#2563EB"
        ).pack(pady=100)

        tk.Label(
            self.main_frame,
            text="Đang lấy đoạn văn từ Wikipedia API",
            font=("Arial", 13),
            bg="#F4F6FA",
            fg="#555555"
        ).pack()

        threading.Thread(
            target=self.load_api_article,
            daemon=True
        ).start()
        self.after(100, self.check_api_result)

    def load_api_article(self):
        try:
            article = self.api_manager.get_random_paragraph()
            self.api_queue.put(("success", article))
        except Exception as error:
            self.api_queue.put(("error", str(error)))

    def check_api_result(self):
        if not self.api_loading:
            return

        try:
            status, result = self.api_queue.get_nowait()
        except queue.Empty:
            self.after(100, self.check_api_result)
            return

        self.api_loading = False

        if status == "success":
            print("Đã lấy bài:", result["title"])
            self.show_typing_screen(
                article_text=result["text"],
                article_title=result["title"],
                source="api",
                result_source_type="api"
            )
        else:
            messagebox.showerror(
                "Lỗi API",
                f"Không thể lấy dữ liệu:\n{result}"
            )
            self.show_home_screen()

    # ==============================
    # QUẢN LÝ NGƯỜI DÙNG VÀ LỊCH SỬ
    # ==============================

    def show_user_screen(self):
        self.clear_screen()

        tk.Label(
            self.main_frame,
            text="QUẢN LÝ NGƯỜI DÙNG",
            font=("Arial", 23, "bold"),
            bg="#F4F6FA",
            fg="#2563EB"
        ).pack(pady=(25, 8))

        tk.Label(
            self.main_frame,
            text=f"Người dùng hiện tại: {self.current_user['username']}",
            font=("Arial", 14),
            bg="#F4F6FA",
            fg="#333333"
        ).pack(pady=8)

        history = self.db_manager.get_user_history(
            self.current_user["id"],
            limit=10
        )

        tk.Label(
            self.main_frame,
            text="10 kết quả luyện tập gần đây",
            font=("Arial", 12, "bold"),
            bg="#F4F6FA"
        ).pack(pady=(12, 5))

        if history:
            history_text = "\n".join(
                f"WPM: {row['wpm']:.1f} | "
                f"Accuracy: {row['accuracy']:.1f}% | "
                f"Errors: {row['errors']} | {row['created_at']}"
                for row in history
            )
        else:
            history_text = "Bạn chưa có kết quả luyện tập nào."

        history_box = tk.Label(
            self.main_frame,
            text=history_text,
            font=("Arial", 10),
            bg="white",
            fg="#333333",
            justify="left",
            anchor="w",
            padx=14,
            pady=12,
            wraplength=800
        )
        history_box.pack(padx=35, pady=8, fill="x")

        tk.Button(
            self.main_frame,
            text="Đổi người dùng",
            font=("Arial", 11),
            command=self.switch_user
        ).pack(pady=8)

        tk.Button(
            self.main_frame,
            text="Quay lại",
            font=("Arial", 11),
            command=self.show_home_screen
        ).pack(pady=5)

    def switch_user(self):
        username = simpledialog.askstring(
            "Đổi người dùng",
            "Nhập tên người dùng:",
            parent=self
        )

        if username is None:
            return

        username = username.strip()
        if not username:
            messagebox.showwarning(
                "Thiếu tên người dùng",
                "Tên người dùng không được để trống."
            )
            return

        try:
            self.current_user = self.db_manager.add_or_get_user(username)
            self.show_home_screen()
        except Exception as error:
            messagebox.showerror(
                "Lỗi Database",
                f"Không thể đổi người dùng:\n{error}"
            )

    # ==============================
    # BẢNG XẾP HẠNG
    # ==============================

    def show_leaderboard(self):
        self.clear_screen()

        tk.Label(
            self.main_frame,
            text="BẢNG XẾP HẠNG",
            font=("Arial", 24, "bold"),
            bg="#F4F6FA",
            fg="#2563EB"
        ).pack(pady=25)

        try:
            rows = self.db_manager.get_leaderboard(limit=10)
        except Exception as error:
            messagebox.showerror(
                "Database",
                f"Không thể tải bảng xếp hạng:\n{error}"
            )
            self.show_home_screen()
            return

        if not rows:
            tk.Label(
                self.main_frame,
                text="Chưa có kết quả nào được lưu.",
                font=("Arial", 13),
                bg="#F4F6FA",
                fg="#555555"
            ).pack(pady=40)
        else:
            columns = ("rank", "username", "wpm", "accuracy", "tests")
            table = ttk.Treeview(
                self.main_frame,
                columns=columns,
                show="headings",
                height=12
            )

            headings = {
                "rank": "Hạng",
                "username": "Người dùng",
                "wpm": "WPM cao nhất",
                "accuracy": "Độ chính xác",
                "tests": "Số lượt luyện"
            }
            widths = {
                "rank": 70,
                "username": 220,
                "wpm": 150,
                "accuracy": 160,
                "tests": 130
            }

            for column in columns:
                table.heading(column, text=headings[column])
                table.column(column, width=widths[column], anchor="center")

            for index, row in enumerate(rows, start=1):
                table.insert(
                    "",
                    "end",
                    values=(
                        index,
                        row["username"],
                        f"{row['best_wpm']:.1f}",
                        f"{row['best_accuracy']:.1f}%",
                        row["total_tests"]
                    )
                )

            table.pack(padx=25, pady=10)

        tk.Button(
            self.main_frame,
            text="Quay lại",
            font=("Arial", 11),
            command=self.show_home_screen
        ).pack(pady=12)

    # ==============================
    # THOÁT ỨNG DỤNG
    # ==============================

    def exit_app(self):
        if messagebox.askyesno(
            "Thoát",
            "Bạn có chắc chắn muốn thoát?"
        ):
            self.destroy()


if __name__ == "__main__":
    app = MouseTypingApp()
    app.mainloop()
