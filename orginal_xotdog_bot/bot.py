"""
Orginal Xotdog Bot — Asosiy fayl
"""
import asyncio
import json
import logging
from pathlib import Path
from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart, Command
from aiohttp import web
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton, WebAppInfo, ReplyKeyboardRemove,
    LabeledPrice, PreCheckoutQuery
)
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

import database as db
from config import (
    BOT_TOKEN, ADMIN_IDS, WEBAPP_URL, RESTAURANT_NAME,
    RESTAURANT_PHONE, RESTAURANT_ADDRESS, PORT
)
# To'lov: hozircha faqat naqt pul

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
router = Router()
BASE_DIR = Path(__file__).resolve().parent

# ── Matnlar (uz/ru) ───────────────────────────────────────

T = {
    "uz": {
        "start":        "👋 Assalomu alaykum! <b>Orginal Xotdog</b> botiga xush kelibsiz!\n\nTilni tanlang:",
        "lang_chosen":  "✅ O'zbek tili tanlandi!",
        "phone_ask":    "📱 Telefon raqamingizni yuboring:",
        "phone_btn":    "📱 Raqamni yuborish",
        "phone_saved":  "✅ Raqam saqlandi!",
        "menu_btn":     "🛒 Menyu",
        "orders_btn":   "📦 Buyurtmalarim",
        "info_btn":     "ℹ️ Ma'lumot",
        "main_menu":    "Asosiy menyu:",
        "open_menu":    "🌭 Menyuni ochish",
        "info_text":    "🌭 <b>{name}</b>\n📍 {address}\n📞 {phone}\n⏰ 09:00 – 23:00",
        "no_orders":    "Hali buyurtmangiz yo'q.",
        "order_status": {
            "pending":   "⏳ Kutilmoqda",
            "confirmed": "✅ Tasdiqlandi",
            "cooking":   "👨‍🍳 Tayyorlanmoqda",
            "delivering":"🚗 Yetkazilmoqda",
            "done":      "✅ Yetkazildi",
            "cancelled": "❌ Bekor qilindi",
        }
    },
    "ru": {
        "start":        "👋 Привет! Добро пожаловать в <b>Orginal Xotdog</b>!\n\nВыберите язык:",
        "lang_chosen":  "✅ Выбран русский язык!",
        "phone_ask":    "📱 Отправьте ваш номер телефона:",
        "phone_btn":    "📱 Отправить номер",
        "phone_saved":  "✅ Номер сохранён!",
        "menu_btn":     "🛒 Меню",
        "orders_btn":   "📦 Мои заказы",
        "info_btn":     "ℹ️ Информация",
        "main_menu":    "Главное меню:",
        "open_menu":    "🌭 Открыть меню",
        "info_text":    "🌭 <b>{name}</b>\n📍 {address}\n📞 {phone}\n⏰ 09:00 – 23:00",
        "no_orders":    "У вас ещё нет заказов.",
        "order_status": {
            "pending":   "⏳ Ожидание",
            "confirmed": "✅ Подтверждён",
            "cooking":   "👨‍🍳 Готовится",
            "delivering":"🚗 Доставляется",
            "done":      "✅ Доставлен",
            "cancelled": "❌ Отменён",
        }
    }
}

def t(lang, key):
    return T.get(lang, T["uz"]).get(key, key)

def restaurant_info_text(lang):
    return t(lang, "info_text").format(
        name=RESTAURANT_NAME,
        address=RESTAURANT_ADDRESS,
        phone=RESTAURANT_PHONE,
    )

# ── FSM ───────────────────────────────────────────────────

class Reg(StatesGroup):
    lang  = State()
    phone = State()

class Order(StatesGroup):
    address = State()

# ── Klaviaturalar ─────────────────────────────────────────

def lang_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🇺🇿 O'zbek",  callback_data="lang_uz"),
        InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru"),
    ]])

def phone_kb(lang):
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t(lang, "phone_btn"), request_contact=True)]],
        resize_keyboard=True, one_time_keyboard=True
    )

def main_kb(lang):
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(
                text=t(lang, "menu_btn"),
                web_app=WebAppInfo(url=f"{WEBAPP_URL}?lang={lang}")
            )],
            [KeyboardButton(text=t(lang, "orders_btn")),
             KeyboardButton(text=t(lang, "info_btn"))],
        ],
        resize_keyboard=True
    )

def cash_confirm_kb(order_id, lang):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="💵 Naqt pul bilan to'layman" if lang == "uz" else "💵 Оплачу наличными",
            callback_data=f"cash_{order_id}"
        )],
    ])


# ── Mini App web server ───────────────────────────────────

async def webapp_index(request):
    return web.FileResponse(BASE_DIR / "webapp" / "index.html")


async def webapp_menu(request):
    categories = db.get_categories()
    products = db.get_active_products()
    return web.json_response({
        "categories": categories,
        "products": products,
    })


async def start_web_server():
    app = web.Application()
    app.router.add_get("/", webapp_index)
    app.router.add_get("/api/menu", webapp_menu)
    app.router.add_static("/webapp", BASE_DIR / "webapp")
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    logger.info("Mini App web server started on port %s", PORT)
    return runner

# ── Handlerlar ────────────────────────────────────────────

@router.message(CommandStart())
async def cmd_start(msg: Message, state: FSMContext):
    user = db.get_or_create_user(msg.from_user.id, msg.from_user.username, msg.from_user.full_name)
    if user.get("phone"):
        lang = user.get("lang", "uz")
        await msg.answer(t(lang, "main_menu"), reply_markup=main_kb(lang))
    else:
        await msg.answer(T["uz"]["start"], reply_markup=lang_kb(), parse_mode="HTML")
        await state.set_state(Reg.lang)


@router.callback_query(F.data.startswith("lang_"))
async def choose_lang(cq: CallbackQuery, state: FSMContext):
    lang = cq.data.split("_")[1]
    db.set_user_lang(cq.from_user.id, lang)
    await cq.message.edit_text(t(lang, "lang_chosen"))
    await cq.message.answer(t(lang, "phone_ask"), reply_markup=phone_kb(lang))
    await state.set_state(Reg.phone)


@router.message(Reg.phone, F.contact)
async def save_phone(msg: Message, state: FSMContext):
    if msg.contact.user_id and msg.contact.user_id != msg.from_user.id:
        user = db.get_or_create_user(msg.from_user.id, msg.from_user.username, msg.from_user.full_name)
        await msg.answer(t(user.get("lang", "uz"), "phone_ask"), reply_markup=phone_kb(user.get("lang", "uz")))
        return
    phone = msg.contact.phone_number
    db.set_user_phone(msg.from_user.id, phone)
    user = db.get_or_create_user(msg.from_user.id, msg.from_user.username, msg.from_user.full_name)
    lang = user.get("lang", "uz")
    await state.clear()
    await msg.answer(t(lang, "phone_saved"),
                     reply_markup=ReplyKeyboardRemove())
    await msg.answer(t(lang, "main_menu"), reply_markup=main_kb(lang))


@router.message(F.text.in_(["📦 Buyurtmalarim", "📦 Мои заказы"]))
async def my_orders(msg: Message):
    user = db.get_or_create_user(msg.from_user.id, msg.from_user.username, msg.from_user.full_name)
    lang = user.get("lang", "uz")
    conn = db.get_conn()
    orders = conn.execute(
        "SELECT * FROM orders WHERE user_id=? ORDER BY created_at DESC LIMIT 10",
        (msg.from_user.id,)
    ).fetchall()
    conn.close()

    if not orders:
        await msg.answer(t(lang, "no_orders"))
        return

    status_map = t(lang, "order_status")
    lines = []
    for o in orders:
        status_label = status_map.get(o["status"], o["status"])
        lines.append(
            f"📦 #{o['id']} — {o['total_price']:,} so'm\n"
            f"   {status_label} | {o['created_at'][:16]}"
        )
    await msg.answer("\n\n".join(lines))


@router.message(F.text.in_(["ℹ️ Ma'lumot", "ℹ️ Информация"]))
async def info(msg: Message):
    user = db.get_or_create_user(msg.from_user.id, msg.from_user.username, msg.from_user.full_name)
    lang = user.get("lang", "uz")
    await msg.answer(restaurant_info_text(lang), parse_mode="HTML")


# ── WebApp dan buyurtma keladi ────────────────────────────

@router.message(F.web_app_data)
async def webapp_order(msg: Message):
    user = db.get_or_create_user(msg.from_user.id, msg.from_user.username, msg.from_user.full_name)
    lang = user.get("lang", "uz")

    try:
        data = json.loads(msg.web_app_data.data)
    except Exception:
        await msg.answer("❌ Xato. Qaytadan urinib ko'ring.")
        return

    address = str(data.get("address", "")).strip()[:300]
    client_items = data.get("items", [])

    if not client_items:
        await msg.answer("🛒 Savat bo'sh!" if lang=="uz" else "🛒 Корзина пуста!")
        return

    try:
        items, total = db.validate_order_items(client_items)
        order_id = db.create_order(msg.from_user.id, items, total, address, "pending")
    except ValueError as exc:
        logger.warning("Invalid order from user %s: %s", msg.from_user.id, exc)
        await msg.answer("❌ Buyurtma ma'lumotlari noto'g'ri. Menyuni qayta ochib urinib ko'ring.")
        return

    # Buyurtma mazmuni
    lines = []
    for it in items:
        name = it.get("name_uz" if lang=="uz" else "name_ru", it.get("name", ""))
        lines.append(f"  • {name} × {it['qty']} = {it['price'] * it['qty']:,} so'm")

    text = (
        f"🧾 <b>Buyurtma #{order_id}</b>\n\n" if lang=="uz" else
        f"🧾 <b>Заказ #{order_id}</b>\n\n"
    )
    text += "\n".join(lines)
    text += f"\n\n💰 <b>Jami: {total:,} so'm</b>" if lang=="uz" else f"\n\n💰 <b>Итого: {total:,} сум</b>"
    if address:
        text += f"\n📍 {address}"

    pay_title = "💵 To'lov usuli:" if lang=="uz" else "💵 Способ оплаты:"
    await msg.answer(text, parse_mode="HTML")
    await msg.answer(pay_title, reply_markup=cash_confirm_kb(order_id, lang))

    # Adminga xabar
    await notify_admins(msg.bot, order_id, msg.from_user, items, total, address, lang)


async def notify_admins(bot, order_id, user, items, total, address, lang):
    lines = [f"🆕 Yangi buyurtma #{order_id}"]
    lines.append(f"👤 {user.full_name} | @{user.username or '-'} | ID: {user.id}")
    for it in items:
        name = it.get("name_uz", it.get("name", ""))
        lines.append(f"  • {name} × {it['qty']}")
    lines.append(f"💰 Jami: {total:,} so'm")
    if address:
        lines.append(f"📍 {address}")

    status_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👨‍🍳 Tayyorlanmoqda", callback_data=f"status_{order_id}_cooking")],
        [InlineKeyboardButton(text="🚗 Yetkazilmoqda",   callback_data=f"status_{order_id}_delivering")],
        [InlineKeyboardButton(text="✅ Yetkazildi",       callback_data=f"status_{order_id}_done")],
        [InlineKeyboardButton(text="❌ Bekor qilish",     callback_data=f"status_{order_id}_cancelled")],
    ])
    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(admin_id, "\n".join(lines), reply_markup=status_kb)
        except Exception as exc:
            logger.warning("Admin %s ga xabar yuborilmadi: %s", admin_id, exc)


@router.callback_query(F.data.startswith("cash_"))
async def cash_payment(cq: CallbackQuery):
    order_id = int(cq.data.split("_")[1])
    order = db.get_order(order_id)
    if order is None or order["user_id"] != cq.from_user.id:
        await cq.answer("Buyurtma topilmadi", show_alert=True)
        return
    db.set_order_payment(order_id, "cash", paid=False)
    db.update_order_status(order_id, "confirmed")
    user = db.get_or_create_user(cq.from_user.id, cq.from_user.username, cq.from_user.full_name)
    lang = user.get("lang", "uz")
    if lang == "uz":
        confirm_text = (
            f"✅ Buyurtma #{order_id} qabul qilindi!\n\n"
            f"💵 To'lov: Naqt pul (yetkazib berilganda)\n"
            f"📞 Agar savol bo'lsa: +998935241050\n\n"
            f"Tez orada siz bilan bog'lanamiz! 🌭"
        )
    else:
        confirm_text = (
            f"✅ Заказ #{order_id} принят!\n\n"
            f"💵 Оплата: Наличными (при доставке)\n"
            f"📞 По вопросам: +998935241050\n\n"
            f"Скоро с вами свяжемся! 🌭"
        )
    await cq.message.edit_text(confirm_text)


@router.callback_query(F.data.startswith("status_"))
async def update_status(cq: CallbackQuery):
    if cq.from_user.id not in ADMIN_IDS:
        return
    _, order_id, status = cq.data.split("_", 2)

    status_labels = {
        "cooking":    "👨‍🍳 Tayyorlanmoqda",
        "delivering": "🚗 Yetkazilmoqda",
        "done":       "✅ Yetkazildi",
        "cancelled":  "❌ Bekor qilindi",
    }
    if status not in status_labels:
        await cq.answer("Noto'g'ri status", show_alert=True)
        return

    order = db.get_order(int(order_id))
    if order is None:
        await cq.answer("Buyurtma topilmadi", show_alert=True)
        return

    db.update_order_status(int(order_id), status)
    await cq.answer(f"Status: {status_labels.get(status, status)}")

    # Foydalanuvchiga xabar
    try:
        await cq.bot.send_message(
            order["user_id"],
            f"📦 Buyurtma #{order_id} holati: {status_labels.get(status, status)}"
        )
    except Exception as exc:
        logger.warning("User %s ga status yuborilmadi: %s", order["user_id"], exc)


# ── Admin buyruqlari ──────────────────────────────────────

@router.message(Command("admin"))
async def admin_panel(msg: Message):
    if msg.from_user.id not in ADMIN_IDS:
        return
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Buyurtmalar",   callback_data="admin_orders")],
        [InlineKeyboardButton(text="🍔 Mahsulotlar",   callback_data="admin_products")],
        [InlineKeyboardButton(text="➕ Mahsulot qo'sh", callback_data="admin_add_product")],
    ])
    await msg.answer("🛠 Admin panel:", reply_markup=kb)


@router.callback_query(F.data == "admin_add_product")
async def admin_add_product_help(cq: CallbackQuery):
    if cq.from_user.id not in ADMIN_IDS:
        return
    await cq.message.answer(
        "Mahsulot qo'shish:\n"
        "/add_product category_id | name_uz | name_ru | desc_uz | desc_ru | price\n\n"
        "Masalan:\n"
        "/add_product 1 | Chili Xot-dog | Чили Хот-дог | Achchiq sous bilan | С острым соусом | 22000\n\n"
        "Narx o'zgartirish:\n"
        "/set_price product_id price\n\n"
        "Yashirish / qayta aktiv qilish:\n"
        "/toggle_product product_id"
    )
    await cq.answer()


@router.message(Command("add_product"))
async def add_product_cmd(msg: Message):
    if msg.from_user.id not in ADMIN_IDS:
        return

    _, _, payload = (msg.text or "").partition(" ")
    parts = [p.strip() for p in payload.split("|")]
    if len(parts) != 6:
        await msg.answer(
            "Format noto'g'ri.\n"
            "/add_product category_id | name_uz | name_ru | desc_uz | desc_ru | price"
        )
        return

    try:
        cat_id = int(parts[0])
        price = int(parts[5])
    except ValueError:
        await msg.answer("category_id va price raqam bo'lishi kerak.")
        return

    if price <= 0:
        await msg.answer("Narx 0 dan katta bo'lishi kerak.")
        return
    if not db.category_exists(cat_id):
        await msg.answer("Bunday kategoriya topilmadi. Kategoriya ID larini '🍔 Mahsulotlar' bo'limidan ko'ring.")
        return

    product_id = db.add_product(cat_id, parts[1], parts[2], parts[3], parts[4], price)
    await msg.answer(f"✅ Mahsulot qo'shildi: #{product_id} {parts[1]} — {price:,} so'm")


@router.message(Command("set_price"))
async def set_price_cmd(msg: Message):
    if msg.from_user.id not in ADMIN_IDS:
        return

    parts = (msg.text or "").split()
    if len(parts) != 3:
        await msg.answer("Format: /set_price product_id price\nMasalan: /set_price 1 18000")
        return

    try:
        product_id = int(parts[1])
        price = int(parts[2])
    except ValueError:
        await msg.answer("product_id va price raqam bo'lishi kerak.")
        return

    if price <= 0:
        await msg.answer("Narx 0 dan katta bo'lishi kerak.")
        return

    if db.update_product_price(product_id, price):
        await msg.answer(f"✅ Mahsulot #{product_id} narxi {price:,} so'm qilib yangilandi.")
    else:
        await msg.answer("Mahsulot topilmadi.")


@router.message(Command("toggle_product"))
async def toggle_product_cmd(msg: Message):
    if msg.from_user.id not in ADMIN_IDS:
        return

    parts = (msg.text or "").split()
    if len(parts) != 2:
        await msg.answer("Format: /toggle_product product_id\nMasalan: /toggle_product 1")
        return

    try:
        product_id = int(parts[1])
    except ValueError:
        await msg.answer("product_id raqam bo'lishi kerak.")
        return

    new_status = db.toggle_product(product_id)
    if new_status is None:
        await msg.answer("Mahsulot topilmadi.")
        return

    label = "aktiv" if new_status else "yashirildi"
    await msg.answer(f"✅ Mahsulot #{product_id} {label}.")


@router.callback_query(F.data == "admin_orders")
async def admin_orders(cq: CallbackQuery):
    if cq.from_user.id not in ADMIN_IDS:
        return
    orders = db.get_all_orders(20)
    if not orders:
        await cq.answer("Buyurtma yo'q"); return
    lines = []
    for o in orders[:15]:
        paid = "✅" if o["paid"] else "❌"
        lines.append(f"#{o['id']} | {o['status']} | {o['total_price']:,} so'm | {paid} | {(o['full_name'] or '-')}")
    await cq.message.answer("\n".join(lines))
    await cq.answer()


@router.callback_query(F.data == "admin_products")
async def admin_products(cq: CallbackQuery):
    if cq.from_user.id not in ADMIN_IDS:
        return
    prods = db.get_all_products()
    lines = []
    for p in prods:
        st = "✅" if p["active"] else "❌"
        lines.append(
            f"{st} #{p['id']} | cat:{p['category_id']} | {p['name_uz']} — {p['price']:,} so'm"
        )
    text = "\n".join(lines) or "Mahsulot yo'q"
    text += (
        "\n\nBuyruqlar:\n"
        "/set_price product_id price\n"
        "/toggle_product product_id\n"
        "/add_product category_id | name_uz | name_ru | desc_uz | desc_ru | price"
    )
    await cq.message.answer(text)
    await cq.answer()


# ── Main ──────────────────────────────────────────────────

async def main():
    db.init_db()
    if not BOT_TOKEN or BOT_TOKEN == "YOUR_BOT_TOKEN":
        raise RuntimeError("BOT_TOKEN sozlanmagan. config.py yoki environment variable orqali kiriting.")
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp  = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    web_runner = await start_web_server()
    try:
        await dp.start_polling(bot)
    finally:
        await web_runner.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
