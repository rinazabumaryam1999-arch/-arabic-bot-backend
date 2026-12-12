import logging
import json
import os
from datetime import datetime, timedelta
from aiohttp import web
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, LabeledPrice, PreCheckoutQuery, Message
from aiogram.client.default import DefaultBotProperties

# Настройки (замените на свои!)
BOT_TOKEN = "9216839963:AAHTb4kj8ZVxEY5f7bPGmPps454lq9QOUTE"  # Получите у @BotFather
WEB_APP_URL = "ВАША_ССЫЛКА_НА_BREWPAGE" # Ссылка на ваше приложение

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
dp = Dispatcher()

# Простая база данных (в реальности лучше использовать SQL)
DB_FILE = "users_db.json"

def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r") as f:
            return json.load(f)
    return {}

def save_db(db):
    with open(DB_FILE, "w") as f:
        json.dump(db, f)

@dp.message(Command("start"))
async def cmd_start(message: Message):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚀 Открыть приложение", web_app=types.WebAppInfo(url=WEB_APP_URL))],
        [InlineKeyboardButton(text="💳 Оплатить подписку (150 Stars)", callback_data="pay_sub")]
    ])
    await message.answer("Ассаламу алейкум! Добро пожаловать в приложение для изучения арабского языка.\n\nНажмите кнопку ниже, чтобы начать.", reply_markup=kb)

@dp.callback_query(F.data == "pay_sub")
async def process_pay(callback: types.CallbackQuery):
    prices = [LabeledPrice(label="Подписка на 1 месяц", amount=150)]
    await bot.send_invoice(
        chat_id=callback.from_user.id,
        title="Подписка на 1 месяц",
        description="Доступ ко всем урокам на 30 дней.",
        payload="monthly_sub",
        provider_token="", 
        currency="XTR",
        prices=prices,
        subscription_period=2592000 # 30 дней
    )
    await callback.answer()

@dp.pre_checkout_query()
async def process_pre_checkout(query: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(query.id, ok=True)

@dp.message(F.successful_payment)
async def process_successful_payment(message: Message):
    user_id = str(message.from_user.id)
    db = load_db()
    expiry_date = (datetime.now() + timedelta(days=30)).isoformat()
    db[user_id] = expiry_date
    save_db(db)
    await message.answer("✅ Оплата прошла! Ваша подписка активирована на 30 дней.")

# API для проверки статуса из вашего HTML-приложения
async def check_sub(request):
    user_id = request.query.get('user_id')
    if not user_id:
        return web.json_response({"status": "error"}, status=400)
    db = load_db()
    expiry = db.get(user_id)
    if not expiry:
        return web.json_response({"status": "trial"})
    expiry_date = datetime.fromisoformat(expiry)
    if expiry_date > datetime.now():
        return web.json_response({"status": "active", "expiry": expiry})
    else:
        return web.json_response({"status": "expired"})

async def main():
    app = web.Application()
    app.router.add_get('/api/check', check_sub)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', int(os.getenv("PORT", 8080)))
    await site.start()
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
