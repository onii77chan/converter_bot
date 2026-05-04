import io
import asyncio
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, BufferedInputFile, InputMediaDocument
from aiogram.fsm.context import FSMContext
from handlers.states import ConversionFSM
from handlers.payments import get_payment_keyboard
from services.security import is_valid_size, validate_file
from services.converter import convert_file
from services.database import get_user_balance, deduct_and_record_conversion

router = Router()

AVAILABLE_FORMATS = ['PDF', 'JPEG', 'PNG', 'WEBP', 'ICO']

# Simple cache to collect media groups (albums)
# Key: media_group_id, Value: list of message objects
media_group_cache = {}

async def process_batch(messages: list[Message], state: FSMContext, bot: Bot):
    user_id = messages[0].from_user.id
    chat_id = messages[0].chat.id

    balance = await get_user_balance(user_id)
    batch_size = len(messages)

    if balance < batch_size:
        keyboard = get_payment_keyboard()
        await bot.send_message(
            chat_id,
            f"Not enough conversions left. You have {balance} left, but sent {batch_size} files. Please purchase a package below.",
            reply_markup=keyboard
        )
        return

    file_data_list = []

    for message in messages:
        if message.document:
            file_obj = message.document
            file_id = file_obj.file_id
            file_size = file_obj.file_size
            file_name = file_obj.file_name
        elif message.photo:
            file_obj = message.photo[-1]
            file_id = file_obj.file_id
            file_size = file_obj.file_size
            file_name = "image.jpg"
        else:
            continue

        if not is_valid_size(file_size):
            await bot.send_message(chat_id, f"File '{file_name}' is too large. Maximum size is 15 MB. Batch aborted.")
            return

        file_info = await bot.get_file(file_id)
        file_bytes_io = io.BytesIO()
        await bot.download_file(file_info.file_path, destination=file_bytes_io)

        real_format = validate_file(file_bytes_io, file_name)
        if not real_format:
            await bot.send_message(chat_id, f"Invalid file format for '{file_name}'. Please send a supported format. Batch aborted.")
            return

        file_data_list.append({
            "bytes": file_bytes_io.getvalue(),
            "real_format": real_format,
            "original_name": file_name
        })

    # Since they can be different formats initially, we will offer all available formats to convert to
    buttons = []
    for fmt in AVAILABLE_FORMATS:
        buttons.append(InlineKeyboardButton(text=fmt, callback_data=f"convert_{fmt}"))

    keyboard_rows = [buttons[i:i+3] for i in range(0, len(buttons), 3)]
    markup = InlineKeyboardMarkup(inline_keyboard=keyboard_rows)

    await state.update_data(batch=file_data_list)
    await bot.send_message(chat_id, f"Successfully loaded {batch_size} files. Choose the target format for the entire batch:", reply_markup=markup)
    await state.set_state(ConversionFSM.Format_Select)


@router.message(ConversionFSM.File_Wait, F.document | F.photo)
async def handle_file(message: Message, state: FSMContext, bot: Bot):
    if not message.media_group_id:
        # Single file
        await process_batch([message], state, bot)
    else:
        # Album / Media Group
        group_id = message.media_group_id
        if group_id not in media_group_cache:
            media_group_cache[group_id] = []

        media_group_cache[group_id].append(message)

        # Give Telegram some time to send all messages in the group
        await asyncio.sleep(2)

        # The first message processes it after the wait
        if group_id in media_group_cache and message == media_group_cache[group_id][0]:
            messages = media_group_cache.pop(group_id)
            await process_batch(messages, state, bot)

@router.callback_query(ConversionFSM.Format_Select, F.data.startswith("convert_"))
async def process_conversion(callback: CallbackQuery, state: FSMContext, bot: Bot):
    target_format = callback.data.split("_")[1]

    await callback.message.edit_text("Processing...")

    data = await state.get_data()
    batch = data.get("batch", [])

    if not batch:
        await callback.message.answer("An error occurred, please send your files again.")
        await state.set_state(ConversionFSM.File_Wait)
        return

    converted_files = []
    user_id = callback.from_user.id

    for file_info in batch:
        file_bytes_io = io.BytesIO(file_info["bytes"])
        source_format = file_info["real_format"]
        original_name = file_info["original_name"]

        # If the file is already in the target format, we can just return it or convert it anyway.
        # We will attempt to convert.

        try:
            converted_io = convert_file(file_bytes_io, source_format, target_format)

            new_ext = target_format.lower()
            if new_ext == 'jpeg':
                new_ext = 'jpg'

            base_name = original_name.rsplit('.', 1)[0] if '.' in original_name else original_name
            new_name = f"{base_name}.{new_ext}"

            converted_files.append((converted_io, new_name))

            # Safe deduction: only deduct if successful
            await deduct_and_record_conversion(user_id)

        except Exception as e:
            await callback.message.answer(f"Error converting '{original_name}': {str(e)}")

    # Send files back
    if converted_files:
        if len(converted_files) == 1:
            input_file = BufferedInputFile(converted_files[0][0].getvalue(), filename=converted_files[0][1])
            await callback.message.answer_document(input_file)
        else:
            # Send as media group
            media = []
            for io_obj, name in converted_files:
                input_file = BufferedInputFile(io_obj.getvalue(), filename=name)
                media.append(InputMediaDocument(media=input_file))

            # Send in chunks of 10 if necessary, but typically batch won't exceed Telegram's limit for now
            # Telegram allows up to 10 items in a media group.
            for i in range(0, len(media), 10):
                await bot.send_media_group(chat_id=callback.message.chat.id, media=media[i:i+10])

        success_text = (
            "✅ **Conversion successfully completed!** Here are your files.\n"
            "All processing was done securely in memory, and your original files have been completely erased from our system. \n"
            "**What's next?** \n"
            "You can send me another file, or even upload a batch of files (as an album) to convert them all at once!\n"
            "📂 *Supported formats:* PDF, JPG, JPEG, PNG, WebP, ICO."
        )
        await callback.message.answer(success_text, parse_mode="Markdown")

    await state.set_state(ConversionFSM.File_Wait)
    # Clear the data
    await state.update_data(batch=[])
    await callback.answer()
