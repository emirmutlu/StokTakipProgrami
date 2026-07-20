import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from app.utils.paths import DATABASE_PATH, ensure_app_directories
from app.utils.security import hash_password


class Database:
    """SQLite bağlantısını ve veritabanı kurulumunu yönetir."""

    @staticmethod
    def connect() -> sqlite3.Connection:
        """Yeni bir SQLite bağlantısı oluşturur."""

        connection = sqlite3.connect(
            DATABASE_PATH,
            timeout=10,
        )

        connection.row_factory = sqlite3.Row

        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 10000")

        return connection

    @classmethod
    @contextmanager
    def connection(cls) -> Iterator[sqlite3.Connection]:
        """
        Sorgulama işlemleri için bağlantı oluşturur
        ve işlem sonunda bağlantıyı kapatır.
        """

        connection = cls.connect()

        try:
            yield connection
        finally:
            connection.close()

    @classmethod
    @contextmanager
    def transaction(cls) -> Iterator[sqlite3.Connection]:
        """
        Veritabanı işlemlerini transaction içinde çalıştırır.

        Hata oluşursa yapılan değişiklikleri geri alır.
        """

        connection = cls.connect()

        try:
            yield connection
            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

    @classmethod
    def initialize(cls) -> None:
        """Klasörleri, tabloları, migration işlemlerini ve kullanıcıyı hazırlar."""

        ensure_app_directories()

        with cls.transaction() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS app_user (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    password_hash TEXT NOT NULL,
                    password_salt TEXT NOT NULL,
                    created_at TEXT NOT NULL
                        DEFAULT (datetime('now', 'localtime')),
                    updated_at TEXT NOT NULL
                        DEFAULT (datetime('now', 'localtime'))
                );


                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    name TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    description TEXT NOT NULL DEFAULT '',
                    image_path TEXT,

                    good_quantity INTEGER NOT NULL DEFAULT 0
                        CHECK (good_quantity >= 0),

                    defective_quantity INTEGER NOT NULL DEFAULT 0
                        CHECK (defective_quantity >= 0),

                    is_active INTEGER NOT NULL DEFAULT 1
                        CHECK (is_active IN (0, 1)),

                    created_at TEXT NOT NULL
                        DEFAULT (datetime('now', 'localtime')),

                    updated_at TEXT NOT NULL
                        DEFAULT (datetime('now', 'localtime'))
                );


                CREATE TABLE IF NOT EXISTS personnel (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    full_name TEXT NOT NULL COLLATE NOCASE,

                    is_active INTEGER NOT NULL DEFAULT 1
                        CHECK (is_active IN (0, 1)),

                    created_at TEXT NOT NULL
                        DEFAULT (datetime('now', 'localtime')),

                    updated_at TEXT NOT NULL
                        DEFAULT (datetime('now', 'localtime'))
                );


                CREATE TABLE IF NOT EXISTS stock_movements (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    product_id INTEGER NOT NULL,
                    personnel_id INTEGER,

                    movement_type TEXT NOT NULL CHECK (
                        movement_type IN (
                            'INITIAL_STOCK',
                            'STOCK_IN_GOOD',
                            'STOCK_IN_DEFECTIVE',
                            'STOCK_OUT_GOOD',
                            'GOOD_TO_DEFECTIVE',
                            'DEFECTIVE_TO_GOOD',
                            'DEFECTIVE_OUT',
                            'CORRECTION'
                        )
                    ),

                    quantity INTEGER NOT NULL
                        CHECK (quantity > 0),

                    good_quantity_before INTEGER NOT NULL
                        CHECK (good_quantity_before >= 0),

                    good_quantity_after INTEGER NOT NULL
                        CHECK (good_quantity_after >= 0),

                    defective_quantity_before INTEGER NOT NULL
                        CHECK (defective_quantity_before >= 0),

                    defective_quantity_after INTEGER NOT NULL
                        CHECK (defective_quantity_after >= 0),

                    person_name TEXT NOT NULL DEFAULT '',
                    description TEXT NOT NULL DEFAULT '',

                    created_at TEXT NOT NULL
                        DEFAULT (datetime('now', 'localtime')),

                    FOREIGN KEY (product_id)
                        REFERENCES products(id)
                        ON DELETE RESTRICT,

                    FOREIGN KEY (personnel_id)
                        REFERENCES personnel(id)
                        ON DELETE SET NULL
                );


                CREATE TABLE IF NOT EXISTS settings (
                    setting_key TEXT PRIMARY KEY,
                    setting_value TEXT NOT NULL
                );


                CREATE INDEX IF NOT EXISTS
                    idx_stock_movements_product_id
                ON stock_movements(product_id);


                CREATE INDEX IF NOT EXISTS
                    idx_stock_movements_created_at
                ON stock_movements(created_at);


                CREATE INDEX IF NOT EXISTS
                    idx_stock_movements_type
                ON stock_movements(movement_type);


                CREATE INDEX IF NOT EXISTS
                    idx_personnel_active_name
                ON personnel(is_active, full_name COLLATE NOCASE);
                """
            )

            cls._ensure_stock_movement_personnel_column(connection)

            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS
                    idx_stock_movements_personnel_id
                ON stock_movements(personnel_id)
                """
            )

            cls._migrate_legacy_personnel(connection)
            cls._create_default_user(connection)
            cls._create_default_settings(connection)

    @staticmethod
    def _ensure_stock_movement_personnel_column(
        connection: sqlite3.Connection,
    ) -> None:
        """Eski veritabanlarına personnel_id alanını ekler."""

        columns = connection.execute(
            "PRAGMA table_info(stock_movements)"
        ).fetchall()

        column_names = {
            str(column["name"])
            for column in columns
        }

        if "personnel_id" in column_names:
            return

        connection.execute(
            """
            ALTER TABLE stock_movements
            ADD COLUMN personnel_id INTEGER
                REFERENCES personnel(id)
                ON DELETE SET NULL
            """
        )

    @staticmethod
    def _migrate_legacy_personnel(
        connection: sqlite3.Connection,
    ) -> None:
        """Eski serbest metin personel adlarını personel tablosuna aktarır."""

        legacy_names = connection.execute(
            """
            SELECT DISTINCT TRIM(person_name) AS full_name
            FROM stock_movements
            WHERE TRIM(person_name) <> ''
            ORDER BY full_name COLLATE NOCASE
            """
        ).fetchall()

        for row in legacy_names:
            full_name = str(row["full_name"]).strip()

            if not full_name:
                continue

            existing = connection.execute(
                """
                SELECT id
                FROM personnel
                WHERE full_name = ? COLLATE NOCASE
                  AND is_active = 1
                LIMIT 1
                """,
                (full_name,),
            ).fetchone()

            if existing is None:
                connection.execute(
                    """
                    INSERT INTO personnel (full_name)
                    VALUES (?)
                    """,
                    (full_name,),
                )

        connection.execute(
            """
            UPDATE stock_movements
            SET personnel_id = (
                SELECT personnel.id
                FROM personnel
                WHERE personnel.full_name = stock_movements.person_name
                    COLLATE NOCASE
                  AND personnel.is_active = 1
                ORDER BY personnel.id
                LIMIT 1
            )
            WHERE personnel_id IS NULL
              AND TRIM(person_name) <> ''
            """
        )

    @staticmethod
    def _create_default_user(
        connection: sqlite3.Connection,
    ) -> None:
        """Kullanıcı yoksa admin / 123456 hesabını oluşturur."""

        user = connection.execute(
            """
            SELECT id
            FROM app_user
            WHERE id = 1
            """
        ).fetchone()

        if user is not None:
            return

        password_hash, password_salt = hash_password("123456")

        connection.execute(
            """
            INSERT INTO app_user (
                id,
                username,
                password_hash,
                password_salt
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                1,
                "admin",
                password_hash,
                password_salt,
            ),
        )

    @staticmethod
    def _create_default_settings(
        connection: sqlite3.Connection,
    ) -> None:
        """Programın varsayılan ayarlarını oluşturur."""

        default_settings = [
            ("automatic_backup", "1"),
            ("appearance_mode", "dark"),
        ]

        connection.executemany(
            """
            INSERT OR IGNORE INTO settings (
                setting_key,
                setting_value
            )
            VALUES (?, ?)
            """,
            default_settings,
        )

        # Tema kullanıcı bilgisayarına göre değişmesin.
        connection.execute(
            """
            UPDATE settings
            SET setting_value = 'dark'
            WHERE setting_key = 'appearance_mode'
            """
        )
