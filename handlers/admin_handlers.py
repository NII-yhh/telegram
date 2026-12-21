
import logging

from functools import wraps

from config import ADMIN_ID
from database import get_users_count, get_admin_overview_stats, get_admin_trade_stats, get_admin_coin_stats, get_admin_active_users_stats


def is_admin(user_id):
    return user_id == ADMIN_ID


def admin_only(bot):

    def decorator(func):

        @wraps(func)
        def wrapper(message):

            user_id = message.from_user.id

            if not is_admin(user_id):
                bot.reply_to(
                    message,
                    "⛔ Доступ запрещён."
                )
                return

            return func(message)

        return wrapper

    return decorator


def register_admin_handlers(bot):

    @bot.message_handler(commands=["admin"])
    @admin_only(bot)
    def admin_command(message):
        bot.reply_to(
            message,
            "🛠 Панель администратора\n\n"
            "/users — количество пользователей"
            "/admin_stats — общая статистика бота"
        )

    @bot.message_handler(commands=["users"])
    @admin_only(bot)
    def users_command(message):
        try:
            users_count = get_users_count()

            bot.reply_to(
                message,
                f"Количество пользователей: {users_count}"
            )

        except Exception:
            logging.exception(
                "Ошибка получения количества пользователей"
            )

            bot.reply_to(
                message,
                "Не удалось получить статистику."
            )

    @bot.message_handler(commands=["admin_stats"])
    @admin_only(bot)
    def admin_stats_command(message):
        statistics = get_admin_overview_stats()
        trade_stats = get_admin_trade_stats()
        active_users = get_admin_active_users_stats()
        buy_count = 0
        sell_count = 0

        for trade_type, count in trade_stats:
            if trade_type == 'BUY':
                buy_count += count
            elif trade_type == 'SELL':
                sell_count += count

        coin_stats = get_admin_coin_stats()
        coins_text = ""
        for coin, count in coin_stats:
            coins_text += f"\n▪️ {coin}: {count}"
        if not coins_text:
            coins_text = "\n▪️ Пока нет активных подписок"
        active_7days = active_users["active_7days"]
        active_30days = active_users["active_30days"]
        text = (
            f"📊 Общая статистика P2P Tracker\n\n"
            f"👥 Всего пользователей: {statistics['users_count']}\n"
            f"🔔 Активных подписок: {statistics['active_subscriptions']}\n"
            f"📨 Всего отправлено уведомлений: {statistics['total_sent']}\n"
            f"🕒 Уведомления за последние 24 часа: {statistics['sent_last_24hours']}\n"
            f"🆕 Новые пользователи за последние 7 дней: {statistics['new_users_7days']}\n"
            f"❌ Неудачные отправки: {statistics['failed']}"
            f"\n\n🟢 BUY: {buy_count}\n"
            f"🔴 SELL: {sell_count}\n\n"
            f"📈 Популярность монет по активным подпискам:"
            f"{coins_text}\n\n"
            f"🟢 Активные пользователи за 7 дней: {active_7days}\n"
            f"🟢 Активные пользователи за 30 дней: {active_30days}\n"

        )

        bot.reply_to(message, text)
