# 🌭 Orginal Xotdog Bot

Telegram Mini App + Bot for fast food ordering with Payme & Click payments.

---

## 📁 Fayl tuzilmasi

```
orginal_xotdog_bot/
├── bot.py           # Asosiy bot (aiogram 3.x)
├── database.py      # SQLite ma'lumotlar bazasi
├── payments.py      # Payme + Click integratsiya
├── config.py        # Tokenlar va sozlamalar
├── webapp/
│   └── index.html   # Telegram Mini App
├── requirements.txt
└── nixpacks.toml    # Railway deploy config
```

---

## 🚀 Deploy qilish (Railway)

### 1. BotFather da bot yarating
```
1. @BotFather → /newbot
2. Nom: Orginal Xotdog
3. Username: orginal_xotdog_bot
4. Token ni saqlang
```

### 2. Mini App uchun hosting
**Vercel yoki Netlify (bepul):**
```bash
# webapp/ papkasini Vercel ga deploy qiling
# vercel.com → New Project → webapp/ papkasini yuklang
# URL oling: https://orginal-xotdog.vercel.app
```

### 3. config.py ni to'ldiring
```python
BOT_TOKEN = "1234567890:AAF..."      # BotFather token
ADMIN_IDS = [123456789]               # Sizning Telegram ID
WEBAPP_URL = "https://orginal-xotdog.vercel.app"

# Payme (my.paycom.uz da ro'yxatdan o'ting)
PAYME_MERCHANT_ID = "..."
PAYME_SECRET_KEY  = "..."

# Click (my.click.uz da ro'yxatdan o'ting)
CLICK_SERVICE_ID  = "..."
CLICK_MERCHANT_ID = "..."
CLICK_SECRET_KEY  = "..."
```

### 4. Railway ga deploy
```bash
# railway.app ga kiring
# New Project → Deploy from GitHub
# Environment variables qo'shing (config.py dagi qiymatlar)
# Deploy tugmasini bosing ✅
```

### 5. BotFather da Menu Button qo'shing
```
@BotFather → /setmenubutton → @sizning_bot → URL ni kiriting
URL: https://orginal-xotdog.vercel.app
```

---

## 💳 To'lov tizimi

### Payme
1. `my.paycom.uz` → Merchant yarating
2. Merchant ID va Secret Key oling
3. `config.py` ga kiriting
4. Webhook URL: `https://sizning-railway-url/payme`

### Click
1. `my.click.uz` → Service yarating
2. Service ID, Merchant ID, Secret Key oling
3. `config.py` ga kiriting

---

## 🛠 Admin buyruqlari

| Buyruq | Vazifa |
|--------|--------|
| `/admin` | Admin panelni ochish |
| Admin panel → Buyurtmalar | So'nggi 20 buyurtma |
| Admin panel → Mahsulotlar | Mahsulotlar ro'yxati |

### Buyurtma statuslari (Telegram orqali)
Admin har bir buyurtma uchun inline tugmalar oladi:
- 👨‍🍳 Tayyorlanmoqda
- 🚗 Yetkazilmoqda  
- ✅ Yetkazildi
- ❌ Bekor qilindi

Mijoz har bir status o'zgarganda xabar oladi.

---

## 🍔 Menyu tahrirlash

`database.py` ichidagi `init_db()` funksiyasida demo mahsulotlar bor.
Yangi mahsulot qo'shish uchun admin panel `/admin` → Mahsulot qo'sh.

---

## 📞 Texnik yordam

Bot muvaffaqiyatli ishlagach:
1. `/start` yuboring
2. Tilni tanlang
3. Telefon raqamni yuboring
4. "🛒 Menyu" tugmasini bosing → Mini App ochiladi
