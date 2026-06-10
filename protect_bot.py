import asyncio
import re
import os
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.types import ChatJoinRequest, ChatMemberUpdated
from aiogram.filters.chat_member_updated import ChatMemberUpdatedFilter, IS_NOT_MEMBER, MEMBER

# Токен твоего официального бота от @BotFather
TOKEN = "8769116606:AAGnhSkw-RAEgvCccyVV8OjhYF-3CEnhr90"

# Регулярное выражение: ищет арабскую вязь, китайские/корейские иероглифы
# Чаще всего спам-боты используют такие символы.
SPAM_PATTERN = re.compile(r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF\u4e00-\u9fff\u3400-\u4dbf]', re.UNICODE)

bot = Bot(token=TOKEN)
dp = Dispatcher()

def is_suspicious(user) -> bool:
    """Функция проверяет, похож ли человек на спам-бота по имени"""
    name = f"{user.first_name or ''} {user.last_name or ''}".strip()
    
    # 1. Если имя полностью пустое (у нормальных людей так не бывает)
    if not name:
        return True
        
    # 2. Если в имени есть арабские или китайские символы
    if SPAM_PATTERN.search(name):
        return True
        
    # 3. Если имя слишком длинное (спамеры пихают рекламу или ссылки прямо в имя)
    if len(name) > 30:
        return True
        
    return False

# ==============================================================================
# СЦЕНАРИЙ 1: Канал/Чат закрыт заявками на вступление (Request to join)
# ==============================================================================
@dp.chat_join_request()
async def handle_join_request(update: ChatJoinRequest):
    user = update.from_user
    name = f"{user.first_name or ''} {user.last_name or ''}".strip()
    
    if is_suspicious(user):
        print(f"[ЗАЩИТА] Заявка отклонена (Подозрение на фейк): {name} (@{user.username})")
        await update.decline()
    else:
        print(f"[ОДОБРЕНО] Принята нормальная заявка: {name} (@{user.username})")
        await update.approve()

# ==============================================================================
# СЦЕНАРИЙ 2: Прямой вход в Канал/Чат (если заявки отключены)
# ==============================================================================
@dp.chat_member(ChatMemberUpdatedFilter(IS_NOT_MEMBER >> MEMBER))
async def handle_new_member(update: ChatMemberUpdated):
    user = update.new_chat_member.user
    name = f"{user.first_name or ''} {user.last_name or ''}".strip()
    
    if is_suspicious(user):
        print(f"[ЗАЩИТА] Мгновенный кик (Подозрение на фейк): {name} (@{user.username})")
        try:
            # Баним пользователя (он вылетает из канала)
            await bot.ban_chat_member(chat_id=update.chat.id, user_id=user.id)
            # И сразу разбаниваем, чтобы он мог зайти когда-нибудь потом, если это была ошибка
            await bot.unban_chat_member(chat_id=update.chat.id, user_id=user.id)
        except Exception as e:
            print(f"Ошибка при кике {name}: {e}")
    else:
        print(f"[ВХОД] Зашел нормальный пользователь: {name} (@{user.username})")

# ==============================================================================
# ВЕБ-СЕРВЕР ДЛЯ РЕНДЕРА (чтобы бот не засыпал)
# ==============================================================================
async def handle(request):
    return web.Response(text="Bot is running!")

async def start_web_server():
    app = web.Application()
    app.router.add_get('/', handle)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()
    print(f"Веб-сервер запущен на порту {port}")

async def main():
    print("="*50)
    print(" 🛡 БОТ-ЗАЩИТНИК УСПЕШНО ЗАПУЩЕН!")
    print("="*50)
    
    # Запускаем фоновый веб-сервер
    await start_web_server()

    print("Ожидание новых подписчиков... (Для остановки жми Ctrl+C)\n")
    
    # resolve_used_update_types автоматически запрашивает нужные права у серверов ТГ
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())

if __name__ == "__main__":
    asyncio.run(main())
