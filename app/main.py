import asyncio
import logging

from app.tg.bot import create_bot

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

async def main():
    bot, dp = create_bot()
    logging.getLogger("vpnbot").info("Starting split bot via app.main")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
