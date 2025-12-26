import asyncio
import logging
import os
import re
from yt_dlp import YoutubeDL
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

# =========================================================
# 1. SOZLAMALAR
# =========================================================
TOKEN = '8506477281:AAHgRfqRjd5PW0xBrp8wcA2sjnYyMw61Pu0'
ADMIN_ID = 123456789  # O'z ID-ingizni kiriting

bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# Foydalanuvchi bazasi
def save_user(user_id):
    if not os.path.exists("users.txt"):
        with open("users.txt", "w") as f: pass
    with open("users.txt", "r") as f:
        users = f.read().splitlines()
    if str(user_id) not in users:
        with open("users.txt", "a") as f:
            f.write(f"{user_id}\n")

# =========================================================
# 2. YUKLASH TIZIMI (Faylni vaqtincha saqlash bilan)
# =========================================================
async def download_from_insta(url, user_id):
    # Har bir foydalanuvchi uchun alohida nom bilan saqlaymiz
    file_name = f"video_{user_id}.mp4"
    
    ydl_opts = {
        'format': 'best',
        'outtmpl': file_name,
        'quiet': True,
        'no_warnings': True,
        # Brauzerga o'xshatish uchun muhim parametrlar
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-us,en;q=0.5',
        },
    }
    
    with YoutubeDL(ydl_opts) as ydl:
        await asyncio.to_thread(ydl.download, [url])
    
    return file_name

# =========================================================
# 3. ADMIN VA START BUYRUQLARI
# =========================================================
@dp.message(Command("start"))
async def start_cmd(message: types.Message):
    save_user(message.from_user.id)
    # Foydalanuvchiga ID chiqmaydi, faqat terminalda ko'rasiz
    print(f"Yangi foydalanuvchi: {message.from_user.full_name} | ID: {message.from_user.id}")
    await message.answer(f"👋 Salom {message.from_user.full_name}!\nInstagram Reels yoki Video linkini yuboring.")

@dp.message(Command("stat"))
async def show_stat(message: types.Message):
    if message.from_user.id == ADMIN_ID:
        if os.path.exists("users.txt"):
            with open("users.txt", "r") as f:
                count = len(f.read().splitlines())
            await message.answer(f"📊 Jami foydalanuvchilar: {count} ta")
    else:
        await message.answer("❌ Bu buyruq faqat admin uchun.")

# =========================================================
# 4. LINKLAR VA FORMATLAR
# =========================================================
@dp.message(F.text.contains("instagram.com"))
async def handle_link(message: types.Message, state: FSMContext):
    save_user(message.from_user.id)
    await state.update_data(current_url=message.text)
    
    builder = InlineKeyboardBuilder()
    builder.row(
        types.InlineKeyboardButton(text="🎬 Videoni yuklash", callback_data="get_video"),
        types.InlineKeyboardButton(text="🎤 Musiqasini olish", callback_data="get_audio")
    )
    await message.answer("Tanlang:", reply_markup=builder.as_markup())

@dp.callback_query(F.data.in_(["get_video", "get_audio"]))
async def process_media(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    url = data.get("current_url")
    
    if not url:
        await callback.message.answer("❌ Xatolik: Link topilmadi. Qayta yuboring.")
        return

    wait_msg = await callback.message.answer("⏳ Serverga yuklanmoqda, kuting...")
    await callback.answer()

    try:
        # Faylni yuklab olish
        path = await download_from_insta(url, callback.from_user.id)
        
        # Telegramga yuborish
        if callback.data == "get_video":
            await callback.message.answer_video(video=types.FSInputFile(path), caption="✅ Tayyor!")
        else:
            await callback.message.answer_voice(voice=types.FSInputFile(path), caption="🎤 Musiqa ajratib olindi!")
        
        await wait_msg.delete()
        
        # Joy bo'shatish uchun faylni o'chiramiz
        if os.path.exists(path):
            os.remove(path)

    except Exception as e:
        logging.error(f"Yuklash xatosi: {e}")
        await wait_msg.edit_text("❌ Xatolik! Instagram bizni blokladi yoki link noto'g'ri. Birozdan so'ng urinib ko'ring.")

# =========================================================
# 5. ISHGA TUSHIRISH
# =========================================================
async def main():
    print("--- Bot yoqildi va ishlashga tayyor ---")
    await dp.start_polling(bot)

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bot to'xtatildi")