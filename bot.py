from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import asyncio
import sqlite3
import random
import time
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

TOKEN = "8728038650:AAFwL0TqUdg5Am6Ur3ud8RTa1T1K6FdUlxc"

bot = Bot(token=TOKEN)
dp = Dispatcher()
ADMIN_ID = 8081525242

class WithdrawState(StatesGroup):
    amount = State()
    game_id = State()
conn = sqlite3.connect("goldhunt.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    balance INTEGER DEFAULT 0,
    opened_cells INTEGER DEFAULT 0,
    last_open INTEGER DEFAULT 0
)
""")

conn.commit()

try:
    cursor.execute(
        "ALTER TABLE users ADD COLUMN last_open INTEGER DEFAULT 0"
    )
    conn.commit()
except:
    pass

try:
    cursor.execute(
        "ALTER TABLE users ADD COLUMN inventory TEXT DEFAULT ''"
    )
    conn.commit()
except:
    pass

# ✔ клавиатура
keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🎁 Открыть ячейку"), KeyboardButton(text="💰 Баланс")],
        [KeyboardButton(text="💸 Вывести GOLD"), KeyboardButton(text= "👤 Профиль")],
        [KeyboardButton(text="🎒 Инвентарь")]
    ],
    resize_keyboard=True
)

@dp.message(CommandStart())
async def start(message: Message):

    cursor.execute(
    "INSERT OR IGNORE INTO users (user_id) VALUES (?)",
    (message.from_user.id,)
)
    conn.commit()
    await message.answer(
        "👋 Добро пожаловать в Gold Hunt!\n\n"
        "Здесь ты можешь получать GOLD за участие в игре с ячейками.\n\n"
        "🎁 Как это работает?\n\n"
        "• Оформи подписку и получи доступ к закрытому каналу.\n"
        "• Получай 1 попытку каждые 3 дня.\n"
        "• Открывай одну из 9 ячеек.\n"
        "• Забирай свою награду до 1000 GOLD.\n"
        "• Накапливай баланс и выводи голду в игру.\n\n"
        "💛 Минимальный вывод: 100 GOLD\n\n"
        "Выбери действие ниже 👇",
        reply_markup=keyboard
    )
@dp.message(F.text == "💰 Баланс")
async def balance(message: Message):

    cursor.execute(
        "SELECT balance FROM users WHERE user_id = ?",
        (message.from_user.id,)
    )

    result = cursor.fetchone()

    await message.answer(
        f"💰 Ваш баланс: {result[0]} GOLD"
    )
@dp.message(F.text == "👤 Профиль")
async def profile(message: Message):

    cursor.execute(
        "SELECT balance, opened_cells FROM users WHERE user_id = ?",
        (message.from_user.id,)
    )

    result = cursor.fetchone()

    await message.answer(
        f"👤 Профиль\n\n"
        f"🆔 ID: {message.from_user.id}\n\n"
        f"💰 Баланс: {result[0]} GOLD\n\n"
        f"🎁 Открыто ячеек: {result[1]}\n\n"
        f"⏳ Следующая попытка:\n"
        f"Доступна сейчас"
    )
@dp.message(F.text == "🎒 Инвентарь")
async def inventory(message: Message):

    cursor.execute(
        "SELECT inventory FROM users WHERE user_id = ?",
        (message.from_user.id,)
    )

    result = cursor.fetchone()[0]

    if not result:
        await message.answer(
            "🎒 Инвентарь пуст."
        )
    else:
        await message.answer(
            f"🎒 Ваш инвентарь:\n\n{result}"
        )
@dp.message(F.text == "💸 Вывести GOLD")
async def withdraw_start(message: Message, state: FSMContext):

    cursor.execute(
        "SELECT balance FROM users WHERE user_id = ?",
        (message.from_user.id,)
    )

    balance = cursor.fetchone()[0]

    if balance < 100:
        await message.answer(
            "❌ Минимальный вывод — 100 GOLD"
        )
        return

    await state.set_state(WithdrawState.amount)

    await message.answer(
        f"💰 Ваш баланс: {balance} GOLD\n\n"
        f"Введите сумму для вывода:"
    )

@dp.message(WithdrawState.amount)
async def withdraw_amount(message: Message, state: FSMContext):

    if not message.text.isdigit():
        await message.answer(
            "❌ Введите число."
        )
        return

    amount = int(message.text)

    cursor.execute(
        "SELECT balance FROM users WHERE user_id = ?",
        (message.from_user.id,)
    )

    balance = cursor.fetchone()[0]

    if amount < 100:
        await message.answer(
            "❌ Минимальный вывод — 100 GOLD"
        )
        return

    if amount > balance:
        await message.answer(
            "❌ Недостаточно GOLD на балансе."
        )
        return

    await state.update_data(amount=amount)

    await state.set_state(WithdrawState.game_id)

    await message.answer(
        "📩 Отправьте ваш @username в Telegram\n\n"
        "Например: @nickname"
    )

@dp.message(WithdrawState.game_id)
async def withdraw_game_id(message: Message, state: FSMContext):

    data = await state.get_data()

    amount = data["amount"]
    username = message.text

    cursor.execute(
        "UPDATE users SET balance = balance - ? WHERE user_id = ?",
        (amount, message.from_user.id)
    )

    conn.commit()

    await bot.send_message(
       ADMIN_ID,
       f"💸 Новая заявка на вывод\n\n"
       f"👤 Telegram ID: {message.from_user.id}\n"
       f"📩 Username: {username}\n"
       f"💰 Сумма: {amount} GOLD"
    )

    await message.answer(
       f"✅ Заявка создана!\n\n"
       f"📩 Username: {username}\n"
       f"💰 Сумма: {amount} GOLD\n\n"
       f"Ожидайте обработки."  
    )

    await state.clear()

@dp.message(F.text == "🎁 Открыть ячейку")
async def open_cell(message: Message):

    cursor.execute(
        "SELECT last_open FROM users WHERE user_id = ?",
        (message.from_user.id,)
    )

    result = cursor.fetchone()
    now = int(time.time())

    if result and result[0] > 0:
        remaining = 259200 - (now - result[0])

        if remaining > 0:
            days = remaining // 86400
            hours = (remaining % 86400) // 3600

            await message.answer(
                f"⏳ Следующая попытка будет доступна через:\n"
                f"{days} д. {hours} ч."
            )
            return

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="1️⃣", callback_data="cell_1"),
                InlineKeyboardButton(text="2️⃣", callback_data="cell_2"),
                InlineKeyboardButton(text="3️⃣", callback_data="cell_3")
            ],
            [
                InlineKeyboardButton(text="4️⃣", callback_data="cell_4"),
                InlineKeyboardButton(text="5️⃣", callback_data="cell_5"),
                InlineKeyboardButton(text="6️⃣", callback_data="cell_6")
            ],
            [
                InlineKeyboardButton(text="7️⃣", callback_data="cell_7"),
                InlineKeyboardButton(text="8️⃣", callback_data="cell_8"),
                InlineKeyboardButton(text="9️⃣", callback_data="cell_9")
            ]
        ]
    )

    await message.answer(
        "🎁 Выберите ячейку:",
        reply_markup=keyboard
    )
from aiogram.types import CallbackQuery

@dp.callback_query(F.data.startswith("cell_"))
async def process_cell(callback: CallbackQuery):

    prize = random.choices(
        [
    ("💛 10 GOLD", 10),
    ("💛 15 GOLD", 15),
    ("💛 25 GOLD", 25),
    ("💛 50 GOLD", 50),
    ("💛 100 GOLD", 100),
    ("🦋 Butterfly Legacy", 0),
    ("🦋 Butterfly Dragon Glass", 0),
    ("🐯 Fang Aureate", 0)
],
       
    weights=[45, 25, 15, 10, 4.5, 0.05, 0.15, 0.30]
    )[0]

    if prize[1] > 0:
        cursor.execute(
            "UPDATE users SET balance = balance + ? WHERE user_id = ?",
            (prize[1], callback.from_user.id)
        )
        conn.commit()

        text = (
            f"🎉 Поздравляем!\n\n"
            f"Вы нашли:\n\n"
            f"{prize[0]}"
        )

    else:

        cursor.execute(
            "SELECT inventory FROM users WHERE user_id = ?",
            (callback.from_user.id,)
        )

        inventory = cursor.fetchone()[0]

        inventory += prize[0] + "\n"

    cursor.execute(
        "UPDATE users SET inventory = ? WHERE user_id = ?",
        (inventory, callback.from_user.id)
    )
    conn.commit()

    text = (
        f"🏆 ДЖЕКПОТ!\n\n"
        f"{prize[0]}\n\n"
        f"Предмет добавлен в инвентарь."
    )

    cursor.execute(
        "UPDATE users SET opened_cells = opened_cells + 1 WHERE user_id = ?",
        (callback.from_user.id,)
    )
    conn.commit()

    cursor.execute(
    "UPDATE users SET last_open = ? WHERE user_id = ?",
    (int(time.time()), callback.from_user.id)
   )
    conn.commit()
    await callback.message.edit_text(text)
    await callback.answer()

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
