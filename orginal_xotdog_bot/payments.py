"""
To'lov tizimi: Payme va Click
"""
import base64
import hmac
import hashlib
from urllib.parse import urlencode
from config import (
    PAYME_MERCHANT_ID, PAYME_SECRET_KEY, PAYME_TEST_MODE,
    CLICK_SERVICE_ID, CLICK_MERCHANT_ID, CLICK_SECRET_KEY,
    WEBAPP_URL
)

# ── PAYME ─────────────────────────────────────────────────

def payme_generate_link(order_id: int, amount_sum: int) -> str:
    """
    Payme to'lov havolasi yaratish
    amount_sum — so'mda (masalan 15000)
    """
    amount_tiyin = amount_sum * 100  # tiyin

    if PAYME_TEST_MODE:
        base = "https://checkout.test.paycom.uz"
    else:
        base = "https://checkout.paycom.uz"

    params = {
        "m": PAYME_MERCHANT_ID,
        "ac.order_id": str(order_id),
        "a": amount_tiyin,
        "c": f"{WEBAPP_URL}/payment/success?order_id={order_id}",
        "ct": 15,   # timeout daqiqa
        "l": "uz"
    }

    param_str = ";".join(f"{k}={v}" for k, v in params.items())
    encoded = base64.b64encode(param_str.encode()).decode()
    return f"{base}/#{encoded}"


def payme_verify_transaction(data: dict) -> dict:
    """
    Payme webhook ni tekshirish
    """
    auth = data.get("_auth", "")
    try:
        decoded = base64.b64decode(auth).decode()
        _login, password = decoded.split(":", 1)
        if not hmac.compare_digest(password, PAYME_SECRET_KEY):
            return {"error": {"code": -32504, "message": "Insufficient privilege"}}
    except Exception:
        return {"error": {"code": -32504, "message": "Auth error"}}
    return {"ok": True}


# ── CLICK ─────────────────────────────────────────────────

def click_generate_link(order_id: int, amount_sum: int) -> str:
    """
    Click to'lov havolasi
    """
    params = {
        "service_id": CLICK_SERVICE_ID,
        "merchant_id": CLICK_MERCHANT_ID,
        "amount": amount_sum,
        "transaction_param": order_id,
        "return_url": f"{WEBAPP_URL}/payment/success?order_id={order_id}",
    }
    return f"https://my.click.uz/services/pay?{urlencode(params)}"


def click_verify_prepare(data: dict) -> bool:
    """
    Click PREPARE so'rovini tasdiqlash
    """
    sign_str = (
        f"{data.get('click_trans_id')}"
        f"{CLICK_SERVICE_ID}"
        f"{CLICK_SECRET_KEY}"
        f"{data.get('merchant_trans_id')}"
        f"{data.get('amount')}"
        f"{data.get('action')}"
        f"{data.get('sign_time')}"
    )
    sign = hashlib.md5(sign_str.encode()).hexdigest()
    return hmac.compare_digest(sign, data.get("sign_string", ""))


def click_verify_complete(data: dict) -> bool:
    """
    Click COMPLETE so'rovini tasdiqlash
    """
    sign_str = (
        f"{data.get('click_trans_id')}"
        f"{CLICK_SERVICE_ID}"
        f"{CLICK_SECRET_KEY}"
        f"{data.get('merchant_trans_id')}"
        f"{data.get('merchant_prepare_id')}"
        f"{data.get('amount')}"
        f"{data.get('action')}"
        f"{data.get('sign_time')}"
    )
    sign = hashlib.md5(sign_str.encode()).hexdigest()
    return hmac.compare_digest(sign, data.get("sign_string", ""))
