from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from handlers.states import ConversionFSM
from services.database import get_or_create_user

router = Router()

@router.message(Command("start"))
async def start_cmd(message: Message, state: FSMContext):
    user_data = await get_or_create_user(message.from_user.id)
    conversions_left = user_data["conversions_left"]

    await message.answer(
        f"Hello! Send me a file or an album of files (PDF, JPG, JPEG, PNG, WebP, or ICO) for conversion.\n\n"
        f"You have {conversions_left} conversions available."
    )
    await state.set_state(ConversionFSM.File_Wait)
