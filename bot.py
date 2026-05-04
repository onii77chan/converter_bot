import asyncio
import logging
from aiogram import Bot, Dispatcher
from config import settings
from handlers import start, conversion, payments
from services.database import init_db

async def main():
    logging.basicConfig(level=logging.INFO)

    # Initialize the database
    await init_db()

    bot = Bot(token=settings.bot_token)
    dp = Dispatcher()

    # Include routers
    dp.include_router(start.router)
    dp.include_router(payments.router)
    dp.include_router(conversion.router)

    # Start polling
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
