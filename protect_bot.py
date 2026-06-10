import asyncio
import re
import os
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.types import ChatJoinRequest, ChatMemberUpdated
from aiogram.filters.chat_member_updated import ChatMemberUpdatedFilter, IS_NOT_MEMBER, MEMBER

# Токен твоего официального бота от @BotFather берем из переменных окружения
TOKEN = os.environ.get("BOT_TOKEN", "")

# Регулярное выражение: ищет арабскую вязь, китайские/корейские иероглифы, 
# а также индийские (хинди, каннада, телугу, тамильский) и тайские символы.
SPAM_PATTERN = re.compile(r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF\u4e00-\u9fff\u3400-\u4dbf\u0e00-\u0e7f\u0900-\u097f\u0980-\u09ff\u0a00-\u0a7f\u0a80-\u0aff\u0b00-\u0b7f\u0b80-\u0bff\u0c00-\u0c7f\u0c80-\u0cff\u0d00-\u0d7f\u0d80-\u0dff\u1000-\u109f\u1780-\u17ff]', re.UNICODE)

bot = Bot(token=TOKEN)
dp = Dispatcher()

def is_suspicious(user) -> bool:
    """Функция проверяет, похож ли человек на спам-бота по имени"""
    name = f"{user.first_name or ''} {user.last_name or ''}".strip()
    
    # 1. Если имя полностью пустое
    if not name:
        return True
        
    # 2. Мошенники часто ставят имена Telegram, Admin, Support
    lower_name = name.lower()
    if 'telegram' in lower_name or 'admin' in lower_name or 'support' in lower_name:
        return True

    # 3. Если в имени есть арабские, китайские, тайские или индийские символы
    if SPAM_PATTERN.search(name):
        return True
        
    # 4. Проверка на странные имена с кучей подчеркиваний (типа S_H_U_R_A_I_F_E)
    if name.count('_') >= 3:
        return True
        
    # 5. Если имя слишком длинное (часто пихают рекламу)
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
