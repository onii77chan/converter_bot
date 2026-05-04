import aiosqlite
import datetime

DB_PATH = "/tmp/bot_database.db"

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                conversions_left INTEGER DEFAULT 10,
                total_converted INTEGER DEFAULT 0,
                last_daily_bonus DATE
            )
        ''')
        await db.commit()

async def get_or_create_user(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT conversions_left, total_converted, last_daily_bonus FROM users WHERE user_id = ?", (user_id,)) as cursor:
            row = await cursor.fetchone()

        today = datetime.date.today().isoformat()

        if row is None:
            # New user: welcome bonus of 10
            await db.execute(
                "INSERT INTO users (user_id, conversions_left, total_converted, last_daily_bonus) VALUES (?, ?, ?, ?)",
                (user_id, 10, 0, today)
            )
            await db.commit()
            return {"conversions_left": 10, "total_converted": 0, "last_daily_bonus": today}

        conversions_left, total_converted, last_daily_bonus = row

        # Check daily bonus replenishment logic
        if last_daily_bonus != today:
            # If on a new calendar day and conversions_left is < 3, replenish up to 3.
            if conversions_left < 3:
                conversions_left = 3

            await db.execute(
                "UPDATE users SET conversions_left = ?, last_daily_bonus = ? WHERE user_id = ?",
                (conversions_left, today, user_id)
            )
            await db.commit()

        return {"conversions_left": conversions_left, "total_converted": total_converted, "last_daily_bonus": today}

async def add_conversions(user_id: int, amount: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET conversions_left = conversions_left + ? WHERE user_id = ?", (amount, user_id))
        await db.commit()

async def get_user_balance(user_id: int) -> int:
    user = await get_or_create_user(user_id)
    return user["conversions_left"]

async def deduct_and_record_conversion(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET conversions_left = conversions_left - 1, total_converted = total_converted + 1 WHERE user_id = ?",
            (user_id,)
        )
        await db.commit()
