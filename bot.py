import re
from html import escape

from aiogram import Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from catalog import CATEGORIES, SOURCE_DATE, TOTAL_BENEFITS

dp = Dispatcher()
VERSION = "2.0.0"
PAGE_SIZE = 8
NOTICE = (
    "Справочная информация по предоставленному материалу. "
    "Право на поддержку, размер и порядок оформления уточняйте в ведомстве: "
    "они зависят от региона и действующих правил."
)


def normalize(text):
    return " ".join(re.findall(r"[а-яa-z0-9]+", text.lower().replace("ё", "е")))


def tokens(text):
    aliases = {"коммуналка": "жкх", "коммунальные": "жкх", "детсад": "детском саду",
               "маткапитал": "материнский капитал", "пенсионерам": "пенсионер",
               "пенсионеры": "пенсионер", "лекарства": "лекарств"}
    words = " ".join(aliases.get(t, t) for t in normalize(text).split()).split()
    return [t[:7] for t in words if len(t) > 1 and t not in {"по", "на", "для", "от", "как", "мне"}]


def search(query):
    words = tokens(query)
    if not words:
        return []
    results = []
    for ci, cat in enumerate(CATEGORIES):
        for bi, benefit in enumerate(cat["benefits"]):
            name = normalize(benefit["name"])
            haystack = normalize(" ".join([cat["name"], cat["keywords"], *benefit.values()]))
            if all(word in haystack for word in words):
                results.append((sum(word in name for word in words), ci, bi))
    return [(ci, bi) for _, ci, bi in sorted(results, key=lambda x: -x[0])]


def main_keyboard():
    kb = InlineKeyboardBuilder()
    for i, cat in enumerate(CATEGORIES):
        kb.button(text=cat["label"], callback_data=f"cat:{i}")
    kb.adjust(2)
    footer = InlineKeyboardBuilder()
    footer.button(text="🔎 Как искать", callback_data="help")
    footer.button(text="ℹ️ О справочнике", callback_data="about")
    kb.row(*list(footer.buttons))
    return kb.as_markup()


def category_keyboard(ci):
    kb = InlineKeyboardBuilder()
    for bi, benefit in enumerate(CATEGORIES[ci]["benefits"]):
        kb.button(text=benefit["name"], callback_data=f"b:{ci}:{bi}")
    kb.button(text="← Все категории", callback_data="menu")
    kb.adjust(1)
    return kb.as_markup()


def card(ci, bi):
    cat = CATEGORIES[ci]
    b = cat["benefits"][bi]
    text = (
        f"📌 <b>{escape(b['name'])}</b>\n"
        f"👥 {escape(cat['name'])}\n\n"
        f"<b>Вид поддержки:</b> {escape(b['kind'])}\n"
        f"<b>Условия:</b> {escape(b['condition'])}\n"
        f"<b>Куда обращаться:</b> {escape(b['office'])}\n\n"
        f"<i>{NOTICE}</i>"
    )
    kb = InlineKeyboardBuilder()
    if "СФР" in b["office"]:
        kb.button(text="Официальный сайт СФР", url="https://sfr.gov.ru/grazhdanam/socialnaya_podderzhka")
    if "ФНС" in b["office"]:
        kb.button(text="Официальный сайт ФНС", url="https://www.nalog.gov.ru/")
    kb.button(text="← К мерам категории", callback_data=f"cat:{ci}")
    kb.button(text="Все категории", callback_data="menu")
    kb.adjust(1)
    return text, kb.as_markup()


HELP = (
    "🔎 <b>Поиск мер поддержки</b>\n\n"
    "Напишите название меры или свою категорию. Например:\n"
    "• ЖКХ\n• маткапитал\n• многодетные\n• инвалидность\n• пособие по безработице\n\n"
    "Можно уточнить: «ЖКХ пенсионерам», «проезд студентам».\n"
    "/menu — все категории\n/search запрос — поиск\n/about — о справочнике"
)


def about():
    return (
        f"ℹ️ <b>Навигатор мер поддержки</b>\n\n"
        f"Категорий: {len(CATEGORIES)}. Карточек: {TOTAL_BENEFITS}.\n"
        f"Версия {VERSION}. Материал добавлен {SOURCE_DATE}.\n\n"
        "Перечень перенесён с пяти предоставленных скриншотов. "
        "Дата добавления не означает подтверждение актуальности всех льгот.\n\n"
        f"{NOTICE}\n\n"
        '<a href="https://sfr.gov.ru/grazhdanam/socialnaya_podderzhka">Меры поддержки СФР</a>\n'
        '<a href="https://www.nalog.gov.ru/">ФНС России</a>\n'
        '<a href="https://mintrud.gov.ru/vozmozhnosti/maloobespechennym-grazhdam">Поддержка малообеспеченных — Минтруд</a>'
    )


async def menu(message):
    await message.answer(
        "Здравствуйте! Выберите категорию или напишите, какая помощь вас интересует.\n\n"
        f"Категорий: {len(CATEGORIES)}. Карточек мер поддержки: {TOTAL_BENEFITS}.\n"
        "Например: «ЖКХ», «маткапитал», «стипендия».\n\n"
        "Условия зависят от региона; уточняйте их в указанном ведомстве.",
        reply_markup=main_keyboard(),
    )


@dp.message(CommandStart())
@dp.message(Command("menu"))
async def start(message: Message):
    await menu(message)


@dp.message(Command("help"))
async def help_command(message: Message):
    await message.answer(HELP, reply_markup=main_keyboard())


@dp.message(Command("about"))
async def about_command(message: Message):
    await message.answer(about(), reply_markup=main_keyboard())


def short_query(text):
    # Telegram callback_data limit: 64 bytes; reserve space for prefix and page.
    return text.strip().encode("utf-8")[:48].decode("utf-8", errors="ignore")


async def show_results(message, query, page=0):
    query = short_query(query)
    if not tokens(query):
        await message.answer(HELP)
        return
    matches = search(query)
    if not matches:
        await message.answer(
            f"По запросу «{escape(query)}» ничего не найдено.\n"
            "Попробуйте короче: «ЖКХ», «проезд», «дети» или выберите категорию.",
            reply_markup=main_keyboard(),
        )
        return
    pages = (len(matches) + PAGE_SIZE - 1) // PAGE_SIZE
    page = max(0, min(page, pages - 1))
    kb = InlineKeyboardBuilder()
    for ci, bi in matches[page * PAGE_SIZE:(page + 1) * PAGE_SIZE]:
        label = f"{CATEGORIES[ci]['benefits'][bi]['name']} · {CATEGORIES[ci]['label']}"
        kb.button(text=label, callback_data=f"b:{ci}:{bi}")
    kb.adjust(1)
    nav = InlineKeyboardBuilder()
    if page:
        nav.button(text="← Назад", callback_data=f"s:{page-1}:{query}")
    if page + 1 < pages:
        nav.button(text="Далее →", callback_data=f"s:{page+1}:{query}")
    buttons = list(nav.buttons)
    if buttons:
        kb.row(*buttons)
    kb.button(text="Все категории", callback_data="menu")
    await message.answer(
        f"🔎 «{escape(query)}»: найдено {len(matches)}. Страница {page+1}/{pages}.\n"
        "Выберите меру с нужной категорией:", reply_markup=kb.as_markup(),
    )


@dp.callback_query()
async def navigate(callback: CallbackQuery):
    await callback.answer()
    message = callback.message
    if not isinstance(message, Message):
        return
    data = callback.data or ""
    try:
        if data == "menu":
            await menu(message)
        elif data == "help":
            await message.answer(HELP, reply_markup=main_keyboard())
        elif data == "about":
            await message.answer(about(), reply_markup=main_keyboard())
        elif data.startswith("cat:"):
            ci = int(data.split(":")[1])
            if not 0 <= ci < len(CATEGORIES):
                raise ValueError
            await message.answer(
                f"👥 <b>{escape(CATEGORIES[ci]['name'])}</b>\nВыберите меру поддержки:",
                reply_markup=category_keyboard(ci),
            )
        elif data.startswith(("b:", "benefit:")):
            if data.startswith("benefit:"):
                ci, bi = 0, int(data.split(":")[1])  # original pension menu buttons
            else:
                _, ci, bi = data.split(":")
                ci, bi = int(ci), int(bi)
            if not 0 <= ci < len(CATEGORIES) or not 0 <= bi < len(CATEGORIES[ci]["benefits"]):
                raise ValueError
            text, keyboard = card(ci, bi)
            await message.answer(text, reply_markup=keyboard)
        elif data.startswith("s:"):
            _, page, query = data.split(":", 2)
            await show_results(message, query, int(page))
        else:
            raise ValueError
    except (ValueError, IndexError):
        await message.answer("Эта кнопка устарела. Откройте меню: /start.")


@dp.message(Command("search"))
async def search_command(message: Message):
    parts = message.text.split(maxsplit=1)
    await show_results(message, parts[1] if len(parts) > 1 else "")


@dp.message(F.text)
async def search_benefit(message: Message):
    await show_results(message, message.text)
