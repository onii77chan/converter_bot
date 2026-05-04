from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from handlers.states import ConversionFSM

router = Router()

@router.message(Command("start"))
async def start_cmd(message: Message, state: FSMContext):
    await message.answer("Привет! Отправь мне файл формата PDF, JPG, JPEG, PNG, WebP или ICO для конвертации.")
    await state.set_state(ConversionFSM.File_Wait)
