import logging
from contextlib import contextmanager
import sqlite3

from config import DB_PATH


@contextmanager
def get_connection():
    connection = sqlite3.connect(DB_PATH)

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
def init_db():
    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_settings (
                user_id INTEGER PRIMARY KEY,
                min_finish_rate INTEGER DEFAULT 95,
                min_amount_cny INTEGER DEFAULT 100
            )
        """)
        cursor.execute("PRAGMA table_info(user_settings)")
        columns = cursor.fetchall()
        column_names = [column[1] for column in columns]
        if "max_amount_cny" not in column_names:
            cursor.execute("""ALTER TABLE user_settings
             ADD COLUMN max_amount_cny INTEGER NOT NULL DEFAULT 5000""")

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS monitoring_subscriptions (
    subscription_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    coin TEXT NOT NULL,
    trade_type TEXT NOT NULL CHECK (trade_type IN ('BUY', 'SELL')),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    UNIQUE (user_id, coin, trade_type)
);"""
        )
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS seen_ads (
    ad_id TEXT PRIMARY KEY,
    coin TEXT NOT NULL,
    trade_type TEXT NOT NULL
);""")
        cursor.execute("""CREATE TABLE IF NOT EXISTS notification_queue(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,
        ad_id TEXT NOT NULL,message_text TEXT NOT NULL,is_sent INTEGER NOT NULL DEFAULT 0,UNIQUE (user_id, ad_id))""")
        cursor.execute("PRAGMA table_info(notification_queue)")
        columns = cursor.fetchall()

        column_names = [column[1] for column in columns]

        if "attempts" not in column_names:
            cursor.execute("""
                ALTER TABLE notification_queue
                ADD COLUMN attempts INTEGER NOT NULL DEFAULT 0
            """)
        if "last_error" not in column_names:
            cursor.execute("""
                            ALTER TABLE notification_queue
                            ADD COLUMN last_error TEXT
                        """)
        if "is_failed" not in column_names:
            cursor.execute("""
                ALTER TABLE notification_queue
                ADD COLUMN is_failed INTEGER NOT NULL DEFAULT 0
            """)
        if "is_processing" not in column_names:
            cursor.execute("""ALTER TABLE notification_queue
                ADD COLUMN is_processing INTEGER NOT NULL DEFAULT 0
            """)
        if "processing_started_at" not in column_names:
            cursor.execute("""
                ALTER TABLE notification_queue
                ADD COLUMN processing_started_at TEXT
            """)
        if  "coin" not in column_names:
            cursor.execute("""ALTER TABLE notification_queue
            ADD COLUMN coin TEXT""")
        if "trade_type" not in column_names:
            cursor.execute("""ALTER TABLE notification_queue
           ADD COLUMN  trade_type TEXT""")


        cursor.execute("""  CREATE TABLE IF NOT EXISTS notification_history (id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,
        ad_id TEXT NOT NULL,message_text TEXT NOT NULL,sent_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP

    )""")
        cursor.execute("PRAGMA table_info(notification_history)")
        columns = cursor.fetchall()
        column_names = [column[1] for column in columns]
        if "coin" not in column_names:
            cursor.execute("""
                       ALTER TABLE notification_history
                       ADD COLUMN coin TEXT
                   """)

        if "trade_type" not in column_names:
            cursor.execute("""
                       ALTER TABLE notification_history
                       ADD COLUMN trade_type TEXT
                   """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                registered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("PRAGMA table_info(users)")
        columns = [column[1] for column in cursor.fetchall()]

        if "last_active_at" not in columns:
            cursor.execute("""
                ALTER TABLE users
                ADD COLUMN last_active_at TEXT
            """)



def save_seen_ad(ad_id, coin, trade_type):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""INSERT INTO seen_ads (ad_id, coin, trade_type)
VALUES (?, ?, ?)
ON CONFLICT(ad_id) DO NOTHING;""", (ad_id, coin, trade_type))
        saved = cursor.rowcount == 1
    return saved


def create_subscription(user_id, coin, trade_type):
    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO monitoring_subscriptions
                (user_id, coin, trade_type)
            VALUES (?, ?, ?)
          ON CONFLICT (user_id, coin, trade_type)
DO UPDATE SET is_active = 1
WHERE monitoring_subscriptions.is_active = 0
            """,
            (user_id, coin, trade_type)
        )

        activated = cursor.rowcount == 1

    return activated
def add_notification(user_id, ad_id, message_text, coin, trade_type):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO notification_queue (user_id, ad_id, message_text, coin, trade_type)
            VALUES (?, ?, ?,?,?)
            ON CONFLICT (user_id, ad_id)
            DO NOTHING
        """, (user_id, ad_id, message_text, coin, trade_type))

    return cursor.rowcount == 1
def mark_notification_failed(notification_id):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            UPDATE notification_queue
            SET is_failed = 1,
                is_processing = 0,
                processing_started_at = NULL
            WHERE id = ?
            AND is_sent = 0
            AND is_failed = 0
        """, (notification_id,))

        failed = cursor.rowcount == 1
        return failed
def claim_pending_notifications():
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""UPDATE notification_queue
SET is_processing = 1,
    processing_started_at = CURRENT_TIMESTAMP
WHERE is_sent = 0
 and is_failed = 0
 and is_processing = 0
RETURNING id, user_id, message_text, attempts""",)
        notifications = cursor.fetchall()
        return notifications
def release_notification(notification_id):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""UPDATE notification_queue
        SET is_processing = 0,
              processing_started_at = NULL
        WHERE id = ?
        AND is_sent = 0
        AND is_failed = 0""",(notification_id,))
        released = cursor.rowcount == 1
        return released
def mark_notification_sent(notification_id):
    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE notification_queue
            SET is_sent = 1,
                is_processing = 0,
                processing_started_at = NULL
            WHERE id = ?
            and is_sent = 0
            AND is_failed = 0
            RETURNING user_id, ad_id, message_text, coin, trade_type""",
        (notification_id,))

        row = cursor.fetchone()

        if row is None:
            return False

        cursor.execute("""
            INSERT INTO notification_history (user_id, ad_id, message_text,coin, trade_type)
            VALUES (?, ?, ?,?,?)
        """, (row[0], row[1], row[2], row[3], row[4]))

    return True

def save_notification_error(notification_id, error_text):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""UPDATE notification_queue
SET last_error = ?
WHERE id = ?
AND is_sent = 0
AND is_failed = 0""",(error_text, notification_id))
        saved = cursor.rowcount == 1
    return saved

def increment_notification_attempts(notification_id):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            UPDATE notification_queue
            SET attempts = attempts + 1
            WHERE id = ?
            AND is_sent = 0
AND is_failed = 0
            RETURNING attempts
        """, (notification_id,))
        result = cursor.fetchone()

        if result is None:
            return None

        attempts = result[0]
        return attempts

def get_user_subscriptions(user_id):
    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute(
            """SELECT subscription_id, user_id, coin, trade_type, is_active
FROM monitoring_subscriptions
WHERE user_id = ?""",
            (user_id,)
        )

        subscriptions = cursor.fetchall()

    return subscriptions

def get_seen_ads(coin, trade_type):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            """
             SELECT ad_id
             FROM seen_ads
             WHERE coin = ?
             AND trade_type = ?
             """,
            (coin, trade_type)
        )
        ads = cursor.fetchall()
    seen_ids = {row[0] for row in ads}
    return seen_ids
def get_stuck_notifications():
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""SELECT id, user_id, processing_started_at
FROM notification_queue
WHERE is_processing = 1
AND processing_started_at < datetime('now', '-10 minutes')
AND is_sent = 0
AND is_failed = 0
""")
        notifications = cursor.fetchall()
        return notifications

def recover_stuck_notifications():
    notifications = get_stuck_notifications()
    recovered_count = 0

    for notification in notifications:
        notification_id = notification[0]
        released = release_notification(notification_id)

        if released:
            logging.info(
                f"Зависшее уведомление {notification_id} возвращено в очередь"
            )
            recovered_count += 1

    return recovered_count


def deactivate_subscription(user_id, coin, trade_type):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""UPDATE monitoring_subscriptions
SET is_active = 0
WHERE user_id = ?
AND coin = ?
AND trade_type = ?
AND is_active = 1""",
        (user_id, coin, trade_type))
        deactivated = cursor.rowcount == 1
    return deactivated


def get_active_subscriptions():
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute( """
        SELECT subscription_id, user_id, coin, trade_type, is_active
        FROM monitoring_subscriptions
        WHERE is_active = 1;
        """)

        subscriptions = cursor.fetchall()
        return subscriptions
def get_subscriptions_by_trade(coin, trade_type):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute( """SELECT subscription_id, user_id, coin, trade_type, is_active
    FROM monitoring_subscriptions
    WHERE coin = ?
    AND trade_type = ?
    AND is_active = 1
    """,
    (coin, trade_type))
        subscriptions = cursor.fetchall()
        return subscriptions
def register_user(user_id):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""INSERT INTO users (user_id)
VALUES (?)
ON CONFLICT(user_id) DO NOTHING""",(user_id,))
        registered = cursor.rowcount == 1
        return registered
def update_user_activity(user_id):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            UPDATE users
            SET last_active_at = CURRENT_TIMESTAMP
            WHERE user_id = ?
        """, (user_id,))
def get_users_count():
    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute("SELECT COUNT(*) FROM users")

        return cursor.fetchone()[0]

def get_user_settings(user_id):
    with get_connection() as connection:
        cursor = connection.cursor()

        # Создаём пользователя, если его ещё нет
        cursor.execute(
            """
            INSERT OR IGNORE INTO user_settings (user_id)
            VALUES (?)
            """,
            (user_id,)
        )

        # Получаем настройки пользователя
        cursor.execute(
            """
            SELECT min_finish_rate, min_amount_cny, max_amount_cny
            FROM user_settings
            WHERE user_id = ?
            """,
            (user_id,)
        )

        settings = cursor.fetchone()
        if settings is None:
            raise ValueError("Не удалось получить настройки пользователя")

        return {
            "min_finish_rate": settings[0],
            "min_amount_cny": settings[1],
            "max_amount_cny": settings[2]
        }

def save_min_finish_rate(user_id, min_finish_rate):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO user_settings (user_id, min_finish_rate)
            VALUES (?, ?)
            ON CONFLICT(user_id)
            DO UPDATE SET min_finish_rate = excluded.min_finish_rate
            """,
            (user_id, min_finish_rate)
        )
def save_max_amount_cny(user_id, max_amount_cny):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO user_settings (user_id, max_amount_cny)
            VALUES (?, ?)
            ON CONFLICT(user_id)
            DO UPDATE SET max_amount_cny = excluded.max_amount_cny
            """,
            (user_id, max_amount_cny)
        )

def save_min_amount_cny(user_id, min_amount_cny):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO user_settings (user_id, min_amount_cny)
            VALUES (?, ?)
            ON CONFLICT(user_id)
            DO UPDATE SET min_amount_cny = excluded.min_amount_cny
            """,
            (user_id, min_amount_cny)
        )
def activate_subscription_by_id(subscription_id, user_id):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""update monitoring_subscriptions set is_active = 1
        where subscription_id = ?
        AND user_id = ?
        AND is_active = 0
        """, (subscription_id, user_id))

        active = cursor.rowcount == 1
    return active
def deactivate_subscription_by_id(subscription_id, user_id):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""update monitoring_subscriptions set is_active = 0
                       WHERE subscription_id = ?
                       AND user_id = ?
                        AND is_active = 1""", (subscription_id, user_id))
        deactivated = cursor.rowcount == 1
    return deactivated

def get_notification_history(user_id):
    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT ad_id, message_text, sent_at
            FROM notification_history
            WHERE user_id = ?
            ORDER BY sent_at DESC
            LIMIT 10
        """, (user_id,))

        rows = cursor.fetchall()

    return rows
def get_notification_stats(user_id):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""SELECT COUNT(*) FROM notification_history
        WHERE user_id = ?
        """, (user_id,))
        total = cursor.fetchone()[0]
        cursor.execute("""
            SELECT COUNT(*)
            FROM notification_history
            WHERE user_id = ?
            AND sent_at >= datetime('now', '-24 hours')
        """, (user_id,))
        sent_last_24h = cursor.fetchone()[0]
        cursor.execute("""
        SELECT COUNT(*)
        FROM notification_history
        WHERE user_id = ?
        AND sent_at >= datetime('now', '-7 days')"""
                       , (user_id,))
        sent_last_7days = cursor.fetchone()[0]
        cursor.execute(""" SELECT COUNT(*)
            FROM notification_history
            WHERE user_id = ?
            AND sent_at >= datetime('now', '-30 days')
        """, (user_id,))
        sent_last_30days = cursor.fetchone()[0]
        cursor.execute(""" SELECT COUNT(*)
        FROM notification_history
        WHERE user_id = ?
        AND date(sent_at) = date('now')""",(user_id,))
        sent_today = cursor.fetchone()[0]
        cursor.execute("""SELECT COUNT(*)
        FROM notification_history
        WHERE user_id = ?
        AND date(sent_at) = date('now', '-1 day')""",(user_id,))
        sent_yesterday = cursor.fetchone()[0]
        cursor.execute("""SELECT COUNT(*)
        FROM notification_history
        WHERE user_id = ?
        AND date(sent_at) = date('now', '-2 day')""",(user_id,))
        sent_day_before = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COUNT(*)
            FROM notification_queue
            WHERE is_failed = 1
             AND user_id = ?
            """, (user_id,))

        failed = cursor.fetchone()[0]
        cursor.execute("""SELECT COUNT(*)
FROM monitoring_subscriptions
WHERE user_id = ?
AND is_active = 1""", (user_id,))
        active_subscriptions = cursor.fetchone()[0]


        return {
            "total_sent": total,
            "sent_last_24h": sent_last_24h,
            "failed": failed,
            "active_subscriptions": active_subscriptions,
            "sent_last_7days": sent_last_7days,
            "sent_last_30days": sent_last_30days,
            "sent_today": sent_today,
            "sent_yesterday": sent_yesterday,
            "sent_day_before": sent_day_before,
        }
def get_notification_stats_by_coin(user_id):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""SELECT coin, COUNT(*)
FROM notification_history
WHERE user_id = ?
AND coin IS NOT NULL
GROUP BY coin
ORDER BY COUNT(*) DESC""", (user_id,))
        rows = cursor.fetchall()
        return rows
def get_notification_stats_by_trade(user_id):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT trade_type, COUNT(*)
            FROM notification_history
            WHERE user_id = ?
            AND trade_type IS NOT NULL
            GROUP BY trade_type
        """, (user_id,))
        rows = cursor.fetchall()
        return rows
def get_admin_overview_stats():
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""SELECT COUNT(*)
FROM users """)
        users_count = cursor.fetchone()[0]
        cursor.execute("""SELECT COUNT(*)
FROM notification_history
        """)
        total = cursor.fetchone()[0]
        cursor.execute("""SELECT COUNT(*)
    FROM users
    WHERE registered_at >= datetime('now', '-7 days')""")
        new_users_7days = cursor.fetchone()[0]
        cursor.execute("""SELECT COUNT(*)
        FROM notification_history
        WHERE sent_at >= datetime('now', '-24 hours')""")
        sent_last_24hours = cursor.fetchone()[0]
        cursor.execute("""SELECT COUNT(*)
        FROM notification_queue
        WHERE is_failed = 1""")
        failed = cursor.fetchone()[0]
        cursor.execute("""SELECT COUNT(*)
        FROM monitoring_subscriptions
        WHERE is_active = 1""")
        active_subscriptions = cursor.fetchone()[0]
        return {
            "total_sent": total,
            "failed": failed,
            "active_subscriptions": active_subscriptions,
            "new_users_7days": new_users_7days,
            "sent_last_24hours": sent_last_24hours,
            "users_count": users_count,
        }
def get_admin_trade_stats():
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""SELECT trade_type, COUNT(*)
        FROM notification_history
         WHERE  trade_type IS NOT NULL
         GROUP BY trade_type""")
        rows = cursor.fetchall()
        return rows

def get_admin_coin_stats():
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""SELECT coin, COUNT(*)
        FROM monitoring_subscriptions
        WHERE is_active = 1
        GROUP BY coin
        ORDER BY COUNT(*) DESC""")
        coins = cursor.fetchall()
        return coins

def get_admin_active_users_stats():
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""SELECT COUNT(*)
        FROM users
        WHERE last_active_at >= datetime('now', '-7 days')""")
        active_7days = cursor.fetchone()[0]
        cursor.execute("""SELECT COUNT(*)
        FROM users
        WHERE last_active_at >= datetime('now', '-30 days')""")
        active_30days = cursor.fetchone()[0]
        return {
            "active_7days": active_7days,
            "active_30days": active_30days,
        }
