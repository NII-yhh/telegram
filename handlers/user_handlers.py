

import logging
from pathlib import Path

from keyboards.user_keyboards import (
    get_coins_keyboard,
    get_trade_keyboard,
    get_subscriptions_keyboard,
    COINS
)

from database import (
    get_user_subscriptions,
    activate_subscription_by_id,
    deactivate_subscription_by_id,
    create_subscription,
    get_notification_history,
    get_notification_stats,
    get_notification_stats_by_coin,
    get_notification_stats_by_trade,
    register_user,
    update_user_activity
)


PHOTO_PATH = Path(__file__).resolve().parent.parent / "photo.png"


def register_user_handlers(bot):

    # История уведомлений
    @bot.message_handler(commands=["history"])
    def history_command(message):
        user_id = message.from_user.id
        history = get_notification_history(user_id)

        if not history:
            bot.send_message(
                message.chat.id,
                "История уведомлений пока пуста."
            )
            return

        text = "📜 История последних уведомлений:\n\n"

        for user in history:
            ad_id = user[0]
            message_text = user[1]
            sent_at = user[2]

            text += f"🆔 Объявление: {ad_id}\n"
            text += f"📩 Сообщение: {message_text}\n"
            text += f"🕒 Дата: {sent_at}\n\n"

        bot.send_message(message.chat.id, text)

    # Запуск бота
    @bot.message_handler(commands=["start"])
    def start_command(message):
        keyboard = get_coins_keyboard()
        register_user(message.from_user.id)
        update_user_activity(message.from_user.id)

        with open(PHOTO_PATH, "rb") as photo:
            bot.send_photo(
                message.chat.id,
                photo,
                caption=(
                    "👋💱 P2P Tracker — мониторинг P2P-ордеров\n\n"
                    "Бот для поиска и анализа P2P-предложений "
                    "по криптовалютам за китайские юани (CNY).\n\n"
                    "🚀 Меньше ручного поиска — больше удобства!"
                )
            )

        bot.send_message(
            message.chat.id,
            """📚 ДОСТУПНЫЕ КОМАНДЫ:

/start — запуск бота и главное меню
/settings — настройка фильтров
/subscriptions — управление подписками
/history — история уведомлений
/stats — персональная статистика

📌 Как пользоваться:
1. Выбери криптовалюту.
2. Выбери направление BUY или SELL.
3. Изучи доступные объявления.
4. Подпишись на интересующую пару.

Выбери криптовалюту:""",
            reply_markup=keyboard
        )

    # Персональная статистика
    @bot.message_handler(commands=["stats"])
    def stats_command(message):
        user_id = message.from_user.id

        # Общая статистика
        stats = get_notification_stats(user_id)

        # Статистика по монетам
        coin_stats = get_notification_stats_by_coin(user_id)
        coin_lines = []
        top_coins = coin_stats[:5]
        top_lines = []
        for coin, count in top_coins:
            top_lines.append(f"{coin} - {count}")
        top_text ="\n".join(top_lines)
        if not top_text:
            top_text = "Пока нет данных"

        for coin, count in coin_stats:
            coin_lines.append(f"{coin} — {count}")

        coin_text = "\n".join(coin_lines)

        if not coin_text:
            coin_text = "Пока нет данных"

        # Статистика по направлениям BUY/SELL
        trade_stats = get_notification_stats_by_trade(user_id)
        trade_lines = []

        for trade, count in trade_stats:
            trade_lines.append(f"{trade} — {count}")

        trade_text = "\n".join(trade_lines)

        if not trade_text:
            trade_text = "Пока нет данных"

        # Формирование сообщения
        text = (
            f"📊 Твоя статистика P2P Tracker\n\n"
            f"📩 Всего отправлено: {stats['total_sent']}\n"
            f"🕒 За последние 24 часа: {stats['sent_last_24h']}\n"
            f"📆 За последние 7 дней: {stats['sent_last_7days']}\n"
            f"🗓 За последние 30 дней: {stats['sent_last_30days']}\n"
            f"📅 Сегодня: {stats['sent_today']}\n"
            f"📅 Вчера: {stats['sent_yesterday']}\n"
            f"📅 Позавчера: {stats['sent_day_before']}\n"
            f"❌ Неудачных отправок: {stats['failed']}\n"
            f"🔔 Активных подписок: {stats['active_subscriptions']}\n"
            f"\n🪙 Статистика по монетам:\n{coin_text}\n"
            f"\n🔄 Статистика по направлениям:\n{trade_text}\n"
            f"\n🏆 Топ-5 монет:\n{top_text}\n"

        )

        bot.send_message(message.chat.id, text)

    # Подписка на выбранную торговую пару
    @bot.callback_query_handler(
        func=lambda call: call.data.startswith("subscribe:")
    )
    def subscribe_callback(call):

        try:
            parts = call.data.split(":")

            if len(parts) != 3:
                bot.answer_callback_query(
                    call.id,
                    "Некорректный запрос",
                    show_alert=True
                )
                return

            action, coin, trade_type = parts

            if action != "subscribe":
                bot.answer_callback_query(
                    call.id,
                    "Некорректное действие",
                    show_alert=True
                )
                return

            if coin not in COINS:
                bot.answer_callback_query(
                    call.id,
                    "Неизвестная криптовалюта",
                    show_alert=True
                )
                return

            if trade_type not in ("BUY", "SELL"):
                bot.answer_callback_query(
                    call.id,
                    "Неизвестное направление торговли",
                    show_alert=True
                )
                return

            user_id = call.from_user.id
            subscriptions = get_user_subscriptions(user_id)

            # Ищем существующую подписку
            for subscription in subscriptions:

                if subscription[2] == coin and subscription[3] == trade_type:

                    # Проверяем, активна ли подписка
                    if subscription[4] == 1:
                        bot.answer_callback_query(
                            call.id,
                            "Ты уже подписан на эту пару",
                            show_alert=True
                        )
                        return

                    # Повторно активируем подписку
                    activated = activate_subscription_by_id(
                        subscription[0],
                        user_id
                    )

                    if activated:
                        bot.answer_callback_query(
                            call.id,
                            f"Подписка на {coin}/{trade_type} успешно активирована!"
                        )
                    else:
                        bot.answer_callback_query(
                            call.id,
                            "Не удалось активировать подписку.",
                            show_alert=True
                        )

                    return

            # Если существующая подписка не найдена,
            # создаём новую
            created = create_subscription(
                user_id,
                coin,
                trade_type
            )

            if created:
                bot.answer_callback_query(
                    call.id,
                    f"Ты успешно подписался на {coin}/{trade_type}!"
                )
            else:
                bot.answer_callback_query(
                    call.id,
                    "Не удалось создать подписку.",
                    show_alert=True
                )

        except Exception:
            logging.exception("Ошибка создания подписки")

            bot.answer_callback_query(
                call.id,
                "Произошла ошибка при оформлении подписки.",
                show_alert=True
            )

    # Выбор криптовалюты
    @bot.callback_query_handler(
        func=lambda call: call.data.startswith("coin:")
    )
    def coin_callback(call):

        parts = call.data.split(":")

        if len(parts) != 2:
            bot.answer_callback_query(
                call.id,
                "Некорректный запрос",
                show_alert=True
            )
            return

        coin = parts[1]

        if coin not in COINS:
            bot.answer_callback_query(
                call.id,
                "Неизвестная криптовалюта",
                show_alert=True
            )
            return

        keyboard = get_trade_keyboard(coin)

        bot.answer_callback_query(call.id)

        bot.edit_message_caption(
            caption=(
                f"Выбрана монета: {coin}\n\n"
                "Выбери направление торговли:"
            ),
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=keyboard
        )

    # Просмотр подписок
    @bot.message_handler(commands=["subscriptions"])
    def subscriptions_command(message):

        user_id = message.from_user.id
        subscriptions = get_user_subscriptions(user_id)

        if subscriptions:
            keyboard = get_subscriptions_keyboard(subscriptions)

            bot.send_message(
                message.chat.id,
                text="Твои подписки:",
                reply_markup=keyboard
            )
        else:
            bot.send_message(
                message.chat.id,
                text=(
                    "У тебя пока нет подписок. "
                    "Выбери криптовалюту и направление торговли, "
                    "чтобы создать первую."
                )
            )

    # Активация и деактивация подписок
    @bot.callback_query_handler(
        func=lambda call: call.data.startswith("subscription:toggle:")
    )
    def subscription_toggle_callback(call):

        try:
            parts = call.data.split(":")

            if len(parts) != 3:
                raise ValueError("Некорректный формат callback")

            subscription_id = int(parts[2])
            user_id = call.from_user.id

            subscriptions = get_user_subscriptions(user_id)
            target_subscription = None

            # Ищем подписку среди подписок пользователя
            for subscription in subscriptions:
                if subscription[0] == subscription_id:
                    target_subscription = subscription
                    break

            if target_subscription is None:
                bot.answer_callback_query(
                    call.id,
                    "Подписка не найдена.",
                    show_alert=True
                )
                return

            # Переключаем статус подписки
            if target_subscription[4] == 1:
                success = deactivate_subscription_by_id(
                    subscription_id,
                    user_id
                )
            else:
                success = activate_subscription_by_id(
                    subscription_id,
                    user_id
                )

            if not success:
                bot.answer_callback_query(
                    call.id,
                    "Не удалось изменить статус подписки.",
                    show_alert=True
                )
                return

            # Получаем обновлённый список
            subscriptions = get_user_subscriptions(user_id)
            keyboard = get_subscriptions_keyboard(subscriptions)

            bot.edit_message_reply_markup(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=keyboard
            )

            bot.answer_callback_query(call.id)

        except Exception:
            logging.exception("Ошибка переключения подписки")

            bot.answer_callback_query(
                call.id,
                "Не удалось изменить подписку.",
                show_alert=True
            )
