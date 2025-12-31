import asyncio
import logging

from dotenv import load_dotenv
import os

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

# Env'ы
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = -1003585521933

# Логгер
logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# -------- Хранилище в памяти --------
# Словарь: user_id → {"name": str, "flat": str}
users_data: dict[int, dict[str, str]] = {}


# -------- FSM --------
class Register(StatesGroup):
    name = State()
    apartment = State()


# -------- /start --------
@dp.message(Command("start"))
async def start(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("Здравствуйте! Ваше имя?")
    await state.set_state(Register.name)


# -------- Имя --------
@dp.message(Register.name)
async def get_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await message.answer("Номер квартиры?")
    await state.set_state(Register.apartment)


# -------- Квартира --------
@dp.message(Register.apartment)
async def get_flat(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    data = await state.get_data()
    name = data["name"]
    apartment = message.text.strip()

    # Сохраняем в памяти
    users_data[user_id] = {"name": name, "apartment": apartment}
    # Чистим FSM
    await state.clear()

    # Создаём инвайт
    invite = await bot.create_chat_invite_link(chat_id=CHAT_ID, member_limit=1)

    await message.answer(
        f"Спасибо!\n\n"
        f"Имя: {name}\n"
        f"Квартира: {apartment}\n\n"
        f"Перейдите по ссылке для входа в чат:\n"
        f"{invite.invite_link}"
    )


# -------- Пользователь вошёл в группу --------
@dp.chat_member()
async def on_user_join(event: types.ChatMemberUpdated):
    if event.chat.id != CHAT_ID:
        return

    if event.new_chat_member.status == "member":
        user = event.new_chat_member.user
        user_id = user.id

        # Пытаемся взять данные из памяти
        user_info = users_data.get(user_id)
        if not user_info:
            logging.warning(f"Нет сохранённых данных для пользователя {user_id}")
            return

        name = user_info["name"]
        apartment = user_info["apartment"]
        title = f"{name}|{apartment}"

        try:
            await bot.promote_chat_member(
                chat_id=CHAT_ID,
                user_id=user.id,
                can_manage_chat=False,
                can_delete_messages=False,
                can_invite_users=False,
                can_pin_messages=True,
            )
            await bot.set_chat_administrator_custom_title(
                chat_id=CHAT_ID, user_id=user.id, custom_title=title
            )
        except Exception as e:
            logging.error(e)


# -------- main --------
async def main():
    print("Bot started")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
