from aiogram import Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder


dp = Dispatcher()

BENEFITS = {
    "Страховая пенсия по старости": {
        "Вид": "Ежемесячная выплата",
        "Условие": "Пенсионный возраст, стаж и баллы",
        "Куда обращаться": "СФР",
    },
    "Социальная доплата до прожиточного минимума": {
        "Вид": "Ежемесячная выплата",
        "Условие": "Пенсия ниже ПМП региона",
        "Куда обращаться": "СФР",
    },
    "Компенсация расходов на ЖКХ": {
        "Вид": "Льгота 30–50%",
        "Условие": "По региональному закону",
        "Куда обращаться": "Соцзащита, МФЦ",
    },
    "Льгота по налогу на имущество": {
        "Вид": "Налоговая",
        "Условие": "Заявление в ФНС",
        "Куда обращаться": "ФНС",
    },
    "Льготы по земельному и транспортному налогам": {
        "Вид": "Налоговые",
        "Условие": "Устанавливаются регионом",
        "Куда обращаться": "ФНС",
    },
    "Бесплатный проезд": {
        "Вид": "Транспортная",
        "Условие": "Оформление соцкарты",
        "Куда обращаться": "Соцзащита, МФЦ",
    },
    "Лекарства, санаторий, проезд к месту лечения": {
        "Вид": "Набор социальных услуг (НСУ)",
        "Условие": "При сохранении соцпакета",
        "Куда обращаться": "СФР",
    },
    "Социальное обслуживание на дому": {
        "Вид": "Услуги соцработника",
        "Условие": "Одинокие/нуждающиеся",
        "Куда обращаться": "Соцзащита",
    },
    "Льгота по взносам на капремонт": {
        "Вид": "Компенсация",
        "Условие": "70 лет — 50%, 80 лет — 100% (регионально)",
        "Куда обращаться": "Соцзащита, МФЦ",
    },
}


def normalize(text: str) -> str:
    return " ".join(text.lower().replace("ё", "е").split())


def find_benefit(query: str):
    query = normalize(query)

    for name, info in BENEFITS.items():
        normalized_name = normalize(name)

        if query == normalized_name or query in normalized_name:
            return name, info

    return None


def format_benefit(name: str, info: dict) -> str:
    return (
        f"📌 <b>{name}</b>\n\n"
        f"📋 <b>Вид:</b> {info['Вид']}\n"
        f"📝 <b>Условие:</b> {info['Условие']}\n"
        f"🏢 <b>Куда обращаться:</b> {info['Куда обращаться']}"
    )


@dp.message(CommandStart())
async def start(message: Message):
    builder = InlineKeyboardBuilder()

    for index, name in enumerate(BENEFITS):
        builder.button(text=name, callback_data=f"benefit:{index}")

    builder.adjust(1)

    await message.answer(
        "Здравствуйте!\n\n"
        "Выберите интересующую вас меру поддержки "
        "или напишите её название сообщением.",
        reply_markup=builder.as_markup(),
    )


@dp.callback_query(F.data.startswith("benefit:"))
async def select_benefit(callback: CallbackQuery):
    try:
        index = int(callback.data.split(":", 1)[1])
        if not 0 <= index < len(BENEFITS):
            raise ValueError
    except (ValueError, IndexError):
        await callback.answer("Выберите меру поддержки заново через /start.")
        return
    if callback.message is None:
        await callback.answer()
        return

    name = list(BENEFITS.keys())[index]
    info = BENEFITS[name]

    await callback.message.answer(format_benefit(name, info))

    await callback.answer()


@dp.message(F.text)
async def search_benefit(message: Message):
    result = find_benefit(message.text)

    if result:
        name, info = result
        await message.answer(format_benefit(name, info))
    else:
        await message.answer(
            "Не удалось найти такую меру поддержки.\n"
            "Попробуйте выбрать её из списка командой /start."
        )
