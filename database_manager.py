
import sqlite3
from pathlib import Path
from contextlib import contextmanager


class DatabaseManager:

    def __init__(self, db_path=None):

        # Đường dẫn đến file SQLite
        if db_path is None:
            db_path = Path(__file__).resolve().with_name(
                "mouse_typing.db"
            )

        self.db_path = Path(db_path)

        # Tạo các bảng nếu chưa tồn tại
        self.create_tables()

    # =================================
    # KẾT NỐI DATABASE
    # =================================

    @contextmanager
    def _connect(self):

        conn = sqlite3.connect(
            self.db_path,
            timeout=10
        )

        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")

        try:
            yield conn
            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

    # =================================
    # TẠO CÁC BẢNG
    # =================================

    def create_tables(self):

        with self._connect() as conn:

            conn.executescript("""

                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS passages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    source TEXT DEFAULT 'manual',
                    language TEXT DEFAULT 'vi',
                    difficulty TEXT DEFAULT 'medium',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS typing_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    user_id INTEGER NOT NULL,

                    passage_id INTEGER,

                    wpm REAL NOT NULL,
                    accuracy REAL NOT NULL,
                    errors INTEGER NOT NULL,

                    duration INTEGER DEFAULT 60,

                    source_type TEXT DEFAULT 'custom',

                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,

                    FOREIGN KEY (user_id)
                        REFERENCES users(id)
                        ON DELETE CASCADE,

                    FOREIGN KEY (passage_id)
                        REFERENCES passages(id)
                        ON DELETE SET NULL
                );

            """)

    # =================================
    # QUẢN LÝ NGƯỜI DÙNG
    # =================================

    def add_or_get_user(self, username):

        username = username.strip()

        if not username:
            raise ValueError("Tên người dùng không được để trống.")

        with self._connect() as conn:

            conn.execute(
                """
                INSERT OR IGNORE INTO users (username)
                VALUES (?)
                """,
                (username,)
            )

            user = conn.execute(
                """
                SELECT * FROM users
                WHERE username = ?
                """,
                (username,)
            ).fetchone()

            return dict(user)

    # =================================
    # QUẢN LÝ ĐOẠN VĂN
    # =================================

    def add_passage(
        self,
        title,
        content,
        source="manual",
        language="vi",
        difficulty="medium"
    ):

        if not title.strip() or not content.strip():
            raise ValueError("Tiêu đề và nội dung không được để trống.")

        with self._connect() as conn:

            cursor = conn.execute(
                """
                INSERT INTO passages (
                    title,
                    content,
                    source,
                    language,
                    difficulty
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    title,
                    content,
                    source,
                    language,
                    difficulty
                )
            )

            return cursor.lastrowid

    # Lấy một đoạn văn ngẫu nhiên
    def get_random_passage(
        self,
        language="vi",
        difficulty="medium"
    ):

        with self._connect() as conn:

            passage = conn.execute(
                """
                SELECT * FROM passages
                WHERE language = ?
                AND difficulty = ?
                ORDER BY RANDOM()
                LIMIT 1
                """,
                (language, difficulty)
            ).fetchone()

            return dict(passage) if passage else None

    # =================================
    # LƯU KẾT QUẢ LUYỆN GÕ
    # =================================

    def save_result(
        self,
        user_id,
        wpm,
        accuracy,
        errors,
        duration=60,
        source_type="custom",
        passage_id=None
    ):

        with self._connect() as conn:

            cursor = conn.execute(
                """
                INSERT INTO typing_results (
                    user_id,
                    passage_id,
                    wpm,
                    accuracy,
                    errors,
                    duration,
                    source_type
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    passage_id,
                    wpm,
                    accuracy,
                    errors,
                    duration,
                    source_type
                )
            )

            return cursor.lastrowid

    # =================================
    # BẢNG XẾP HẠNG
    # =================================

    def get_leaderboard(self, limit=10):

        with self._connect() as conn:

            results = conn.execute(
                """
                SELECT
                    users.username,
                    MAX(typing_results.wpm) AS best_wpm,

                    (
                        SELECT r2.accuracy
                        FROM typing_results AS r2
                        WHERE r2.user_id = users.id
                        ORDER BY r2.wpm DESC, r2.accuracy DESC
                        LIMIT 1
                    ) AS best_accuracy,

                    COUNT(typing_results.id) AS total_tests

                FROM users

                JOIN typing_results
                    ON users.id = typing_results.user_id

                GROUP BY users.id

                ORDER BY best_wpm DESC, best_accuracy DESC

                LIMIT ?
                """,
                (limit,)
            ).fetchall()

            return [dict(row) for row in results]

    # =================================
    # LỊCH SỬ LUYỆN TẬP
    # =================================

    def get_user_history(self, user_id, limit=10):

        with self._connect() as conn:

            results = conn.execute(
                """
                SELECT *
                FROM typing_results

                WHERE user_id = ?

                ORDER BY created_at DESC

                LIMIT ?
                """,
                (user_id, limit)
            ).fetchall()

            return [dict(row) for row in results]


# =====================================
# KIỂM TRA DATABASE ĐỘC LẬP
# =====================================

if __name__ == "__main__":

    db = DatabaseManager()

    print("DATABASE KHỞI TẠO THÀNH CÔNG!")

    print("Đường dẫn:", db.db_path)

    print("Các bảng đã được tạo:")
    print("- users")
    print("- passages")
    print("- typing_results")
