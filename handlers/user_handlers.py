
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
)


PHOTO_PATH = Path(__file__).resolve().parent.parent / "photo.png"


def register_user_handlers(bot):

    @bot.message_handler(commands=["start"])
    def start_command(message):
        keyboard = get_coins_keyboard()

        with open(PHOTO_PATH, "rb") as photo:
            bot.send_photo(
                message.chat.id,
                photo,
                caption=(
                    """👋💱 P2P Tracker — мониторинг P2P-ордеров

Бот для поиска и анализа P2P-предложений по криптовалютам за китайские юани (CNY).

🇨🇳 Важно: пока бот работает только с китайским юанем (CNY). Поддержка других фиатных валют может появиться в будущих обновлениях.

🔎 Что умеет бот?

🪙 Отслеживать предложения по 10 криптовалютам.
📊 Показывать топ-10 ордеров по выбранному направлению.
💰 Помогать сравнивать цены покупки и продажи.
⚡ Упрощать поиск интересных предложений.

📌 Выбери криптовалюту, укажи направление сделки и изучи доступные ордера прямо в Telegram.

⚠️ Важно: цены и доступность предложений могут меняться. Перед сделкой проверяй условия, лимиты и репутацию контрагента на бирже. Бот не гарантирует безопасность или прибыльность сделки.

🚀 Меньше ручного поиска — больше удобства при анализе P2P-рынка!

"""
                    "Выбери криптовалюту:"
                ),
                reply_markup=keyboard
            )

    @bot.callback_query_handler(
        func=lambda call: call.data.startswith("coin:")
    )
    def coin_callback(call):
        parts = call.data.split(":")

        if len(parts) != 2:
            bot.answer_callback_query(
                call.id,
                "Некорректный запрос"
            )
            return

        coin = parts[1]

        if coin not in COINS:
            bot.answer_callback_query(
                call.id,
                "Неизвестная криптовалюта"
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

            # Ищем подписку среди подписок этого пользователя
            target_subscription = None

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

            # Создаём обновлённую клавиатуру
            keyboard = get_subscriptions_keyboard(subscriptions)

            # Обновляем кнопки в сообщении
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
