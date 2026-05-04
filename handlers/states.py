from aiogram.fsm.state import State, StatesGroup

class ConversionFSM(StatesGroup):
    Idle = State()
    File_Wait = State()
    Format_Select = State()
