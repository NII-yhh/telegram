
import threading
import telebot
from telebot import BaseMiddleware

from config import BOT_TOKEN, ADMIN_ID
from database import init_db, update_user_activity
from services.monitor import run_monitoring_cycle
from handlers.user_handlers import register_user_handlers
from handlers.admin_handlers import register_admin_handlers
from handlers.trade_handlers import register_trade_handlers
from handlers.settings_handlers import register_settings_handlers


if not BOT_TOKEN:
    raise ValueError("Не задан BOT_TOKEN")

if ADMIN_ID == 0:
    raise ValueError("Не задан ADMIN_ID")


# Создаём экземпляр бота
bot = telebot.TeleBot(BOT_TOKEN, use_class_middlewares=True)


class ActivityMiddleware(BaseMiddleware):
    def __init__(self):
        super().__init__()
        self.update_types = ["message", "callback_query"]

    def pre_process(self, update, data):
        user_id = None

        if isinstance(update, telebot.types.Message):
            user_id = update.from_user.id

        elif isinstance(update, telebot.types.CallbackQuery):
            user_id = update.from_user.id

        if user_id is not None:
            update_user_activity(user_id)

    def post_process(self, update, data, exception):
        pass


def main():
    # Инициализируем базу данных
    init_db()

    # Подключаем middleware
    bot.setup_middleware(ActivityMiddleware())

    # Регистрируем обработчики
    register_user_handlers(bot)
    register_admin_handlers(bot)
    register_trade_handlers(bot)
    register_settings_handlers(bot)

    monitor_thread = threading.Thread(
        target=run_monitoring_cycle,
        args=(bot,),
        daemon=True
    )

    print("P2P Tracker запускается...")
    monitor_thread.start()

    # Запускаем бота
    bot.infinity_polling(skip_pending=True)


if __name__ == "__main__":
    main()
