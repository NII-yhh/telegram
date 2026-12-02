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
from pathlib import Path
PHOTO_PATH = Path(__file__).resolve().parent.parent / "photo.png"



def register_user_handlers(bot):
    @bot.message_handler(commands=["start"])
    def start_command(message):
        keyboard = get_coins_keyboard()
        with open(PHOTO_PATH, "rb") as photo:
            bot.send_photo(
                message.chat.id,
                photo,
                caption=( """👋💱 P2P Tracker — мониторинг P2P-ордеров

Бот для поиска и анализа P2P-предложений по криптовалютам за китайские юани (CNY).

🇨🇳 Важно: пока бот работает только с китайским юанем (CNY). Поддержка других фиатных валют может появиться в будущих обновлениях.

🔎 Что умеет бот?

🪙 Отслеживать предложения по 10 криптовалютам.
📊 Показывать топ-10 ордеров по выбранному направлению.
💰 Помогать сравнивать цены покупки и продажи.
⚡ Упрощать поиск интересных предложений.

📌 Выбери криптовалюту, укажи направление сделки и изучи доступные ордера прямо в Telegram.

⚠️ Важно: цены и доступность предложений могут меняться. Перед сделкой проверяй условия, лимиты и репутацию контрагента на бирже. Бот не гарантирует безопасность или прибыльность сделки.

🚀 Меньше ручного поиска — больше удобства при анализе P2P-рынка!\n\n"""

                            
            "Выбери криптовалюту:"),
        reply_markup=keyboard
        )

    @bot.callback_query_handler(func=lambda call: call.data.startswith("subscription:toggle:"))
    def subscription_toggle_callback(call):
        # Получаем ID подписки из callback_data
        parts = call.data.split(":")
        subscription_id = int(parts[2])

        # Получаем ID пользователя
        user_id = call.from_user.id

        # Получаем подписки пользователя
        subscriptions = get_user_subscriptions(user_id)

        # Ищем нужную подписку
        for subscription in subscriptions:
            if subscription[0] == subscription_id:

                # Если подписка активна — отключаем
                if subscription[4] == 1:
                    deactivate_subscription_by_id(subscription_id, user_id)

                # Если неактивна — активируем
                else:
                    activate_subscription_by_id(subscription_id, user_id)

                # Прекращаем перебор
                break

        # Повторно получаем обновлённый список подписок
        subscriptions = get_user_subscriptions(user_id)

        # Создаём новую клавиатуру
        keyboard = get_subscriptions_keyboard(subscriptions)

        # Обновляем клавиатуру в сообщении
        bot.edit_message_reply_markup(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=keyboard
        )

        # Убираем индикатор загрузки Telegram
        bot.answer_callback_query(call.id)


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
            f"Выбрана монета: {coin}\n\n"
            "Выбери направление торговли:",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=keyboard
        )
    @bot.message_handler(commands=["subscriptions"])
    def subscriptions_command(message):
        user = message.from_user.id
        subscriptions = get_user_subscriptions(user)

        if subscriptions:
            keyboard = get_subscriptions_keyboard(subscriptions)
            bot.send_message(message.chat.id, text = f"Твои подписки", reply_markup=keyboard)
        else:
            bot.send_message(
                message.chat.id,
                text="У тебя пока нет подписок. Выбери криптовалюту и направление торговли, чтобы создать первую."
            )




