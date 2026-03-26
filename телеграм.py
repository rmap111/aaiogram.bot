import asyncio
import aiosqlite
import random
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.formatting import TextMention # Для создания кликабельных имен

TOKEN = '8795590766:AAFo3WA77pw0nb0UXhGTDHC0Ebnqlfpmpdc'

bot = Bot(token=TOKEN)
dp = Dispatcher()
DB_NAME = 'photos.db'

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        # Таблица для фото
        await db.execute('''CREATE TABLE IF NOT EXISTS images (file_id TEXT)''')
        # Таблица для пользователей (чтобы знать, кому писать в ЛС)
        await db.execute('''CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, full_name TEXT)''')
        await db.commit()

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    # Сохраняем пользователя в базу при старте
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("INSERT OR IGNORE INTO users (user_id, full_name) VALUES (?, ?)", 
                         (message.from_user.id, message.from_user.full_name))
        await db.commit()

@dp.message(F.photo)
async def handle_photo(message: types.Message):
    photo_id = message.photo[-1].file_id
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("INSERT INTO images (file_id) VALUES (?)", (photo_id,))
        await db.commit()
    await message.reply("Фото в базе!")

@dp.message(F.text.lower() == "мем")
async def send_random_text(message: types.Message):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT file_id FROM images") as cursor:
            all_photos = await cursor.fetchall()
    if all_photos:
        await message.answer_photo(random.choice(all_photos)[0])

# Новая функция для слова "все"
@dp.message(F.text.lower() == "все")
async def tag_and_send_all(message: types.Message):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT user_id, full_name FROM users") as cursor:
            users = await cursor.fetchall()

    if not users:
        await message.answer("Список пользователей пуст.")
        return

    mentions = []
    for user_id, name in users:
        # 1. Рассылка в личку (пробуем отправить каждому)
        try:
            await bot.send_message(user_id, f"сюда сука! {message.from_user.full_name} хочеь что бы были все!")
        except Exception:
            pass # Если заблокировал бота или не начинал диалог — пропускаем

        # 2. Формируем упоминание для группы (будет синим и кликабельным)
        mentions.append(f"[{name}](tg://user?id={user_id})")

    # Отправляем общий сбор в чат, где написали "все"
    response_text = "📢 **ОБЩИЙ СБОР!**\n\n" + ", ".join(mentions)
    await message.answer(response_text, parse_mode="Markdown")

async def main():
    await init_db()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())