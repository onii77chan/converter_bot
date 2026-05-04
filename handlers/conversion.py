import io
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, BufferedInputFile
from aiogram.fsm.context import FSMContext
from handlers.states import ConversionFSM
from services.security import is_valid_size, validate_file, SUPPORTED_MIME_TYPES
from services.converter import convert_file

router = Router()

AVAILABLE_FORMATS = ['PDF', 'JPEG', 'PNG', 'WEBP', 'ICO']

@router.message(ConversionFSM.File_Wait, F.document | F.photo)
async def handle_file(message: Message, state: FSMContext, bot: Bot):
    # Get file object
    if message.document:
        file_obj = message.document
        file_id = file_obj.file_id
        file_size = file_obj.file_size
        file_name = file_obj.file_name
    else:
        # Photo is an array of PhotoSize, get the largest one
        file_obj = message.photo[-1]
        file_id = file_obj.file_id
        file_size = file_obj.file_size
        file_name = "image.jpg"

    if not is_valid_size(file_size):
        await message.answer("Файл слишком большой. Максимальный размер - 15 МБ.")
        return

    # Download file to memory
    file_info = await bot.get_file(file_id)
    file_bytes_io = io.BytesIO()
    await bot.download_file(file_info.file_path, destination=file_bytes_io)

    real_format = validate_file(file_bytes_io, file_name)

    if not real_format:
        await message.answer("Неверный формат файла. Пожалуйста, отправьте поддерживаемый формат.")
        return

    # Valid format, create inline keyboard
    buttons = []
    for fmt in AVAILABLE_FORMATS:
        if fmt != real_format:
            buttons.append(InlineKeyboardButton(text=fmt, callback_data=f"convert_{fmt}"))

    # Group buttons in rows of 2 or 3
    keyboard_rows = [buttons[i:i+3] for i in range(0, len(buttons), 3)]
    markup = InlineKeyboardMarkup(inline_keyboard=keyboard_rows)

    # Save file bytes in state to avoid redownloading
    await state.update_data(file_data=file_bytes_io.getvalue(), source_format=real_format, file_name=file_name)

    await message.answer("Выберите формат для конвертации:", reply_markup=markup)
    await state.set_state(ConversionFSM.Format_Select)

@router.callback_query(ConversionFSM.Format_Select, F.data.startswith("convert_"))
async def process_conversion(callback: CallbackQuery, state: FSMContext):
    target_format = callback.data.split("_")[1]

    await callback.message.edit_text("Обработка...")

    data = await state.get_data()
    file_data_bytes = data.get("file_data")
    source_format = data.get("source_format")
    original_name = data.get("file_name", "file")

    if not file_data_bytes or not source_format:
        await callback.message.answer("Произошла ошибка, пожалуйста, отправьте файл заново.")
        await state.set_state(ConversionFSM.File_Wait)
        return

    file_bytes_io = io.BytesIO(file_data_bytes)

    try:
        converted_io = convert_file(file_bytes_io, source_format, target_format)

        # Determine new extension
        new_ext = target_format.lower()
        if new_ext == 'jpeg':
            new_ext = 'jpg'

        base_name = original_name.rsplit('.', 1)[0] if '.' in original_name else original_name
        new_name = f"{base_name}.{new_ext}"

        input_file = BufferedInputFile(converted_io.getvalue(), filename=new_name)

        await callback.message.answer_document(input_file)
        await callback.message.answer("Пришлите мне еще один файл для конвертации или выберите формат из поддерживаемых: PDF, JPG, JPEG, PNG, WebP, ICO.")

    except Exception as e:
        await callback.message.answer(f"Ошибка при конвертации: {str(e)}")

    # Keep the prompt state clean, reset state back to File_Wait
    await state.set_state(ConversionFSM.File_Wait)
    await callback.answer()
