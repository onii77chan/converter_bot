from aiogram import Router, F
from aiogram.types import Message, PreCheckoutQuery, InlineKeyboardMarkup, InlineKeyboardButton, LabeledPrice
from services.database import add_conversions, get_user_balance

router = Router()

PACKAGES = {
    "pack_30": {"conversions": 30, "price": 40},
    "pack_50": {"conversions": 50, "price": 50},
    "pack_100": {"conversions": 100, "price": 90},
    "pack_300": {"conversions": 300, "price": 270},
    "pack_500": {"conversions": 500, "price": 450},
    "pack_1000": {"conversions": 1000, "price": 900},
}

def get_payment_keyboard():
    buttons = [
        [InlineKeyboardButton(text="30 Conversions - 40 ⭐️", callback_data="buy_pack_30")],
        [InlineKeyboardButton(text="50 Conversions - 50 ⭐️", callback_data="buy_pack_50")],
        [InlineKeyboardButton(text="100 Conversions - 90 ⭐️", callback_data="buy_pack_100")],
        [InlineKeyboardButton(text="300 Conversions - 270 ⭐️", callback_data="buy_pack_300")],
        [InlineKeyboardButton(text="500 Conversions - 450 ⭐️", callback_data="buy_pack_500")],
        [InlineKeyboardButton(text="1000 Conversions - 900 ⭐️", callback_data="buy_pack_1000")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

@router.callback_query(F.data.startswith("buy_pack_"))
async def process_buy_callback(callback_query, bot):
    pack_id = callback_query.data.replace("buy_", "")
    pack_info = PACKAGES.get(pack_id)

    if not pack_info:
        await callback_query.answer("Invalid package.")
        return

    prices = [LabeledPrice(label=f"{pack_info['conversions']} Conversions", amount=pack_info['price'])]

    await bot.send_invoice(
        chat_id=callback_query.message.chat.id,
        title=f"Buy {pack_info['conversions']} Conversions",
        description=f"Purchase {pack_info['conversions']} conversions to process your files.",
        payload=pack_id,
        currency="XTR",
        prices=prices
    )
    await callback_query.answer()

@router.pre_checkout_query()
async def pre_checkout_handler(pre_checkout_query: PreCheckoutQuery):
    await pre_checkout_query.answer(ok=True)

@router.message(F.successful_payment)
async def successful_payment_handler(message: Message):
    payload = message.successful_payment.invoice_payload
    pack_info = PACKAGES.get(payload)

    if pack_info:
        amount = pack_info["conversions"]
        await add_conversions(message.from_user.id, amount)
        new_balance = await get_user_balance(message.from_user.id)
        await message.answer(f"Thank you for your purchase! Your balance is now {new_balance} conversions.")
    else:
        await message.answer("Payment received, but package information was not found. Please contact support.")
