from aiogram import Bot, Dispatcher
from app.utils.config import settings
from app.tg.handlers import router

def create_bot() -> tuple[Bot, Dispatcher]:
    bot = Bot(settings.BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    return bot, dp
