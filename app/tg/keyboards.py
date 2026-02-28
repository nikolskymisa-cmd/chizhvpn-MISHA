from aiogram.utils.keyboard import InlineKeyboardBuilder

# Официальные ссылки Happ
HAPP_SITE = "https://www.happ.su/main"
HAPP_ANDROID = "https://play.google.com/store/apps/details?id=com.happproxy"
HAPP_IOS = "https://apps.apple.com/us/app/happ-proxy-utility/id6504287215"

def kb_main():
    kb = InlineKeyboardBuilder()
    kb.button(text="🟢 Купить VPN | Продлить", callback_data="main:buy")
    kb.button(text="🔑 Мои ключи", callback_data="my:keys")
    kb.button(text="🆘 Помощь", callback_data="main:help")
    kb.adjust(1, 1, 1)
    return kb.as_markup()

def kb_back_main():
    kb = InlineKeyboardBuilder()
    kb.button(text="⬅️ Главное меню", callback_data="nav:main")
    return kb.as_markup()

def kb_tariffs(mode: str, key_id: int):
    kb = InlineKeyboardBuilder()
    kb.button(text="1 месяц - 50₽", callback_data=f"tariff:{mode}:{key_id}:1")
    kb.button(text="3 месяца - 150₽", callback_data=f"tariff:{mode}:{key_id}:3")
    kb.button(text="1 год - 600₽", callback_data=f"tariff:{mode}:{key_id}:12")
    kb.button(text="⬅️ Главное меню", callback_data="nav:main")
    kb.adjust(1, 1, 1, 1)
    return kb.as_markup()

def kb_key_detail(key_id: int):
    kb = InlineKeyboardBuilder()
    kb.button(text="🔁 Перепривязать этот ключ (relink)", callback_data=f"key:relink:{key_id}")
    kb.button(text="⬅️ К списку ключей", callback_data="nav:keys")
    kb.button(text="⬅️ Главное меню", callback_data="nav:main")
    kb.adjust(1, 1, 1)
    return kb.as_markup()

# Экран для "Купить / Продлить" — выбор ключа для продления
def kb_pick_key_for_buy(keys_rows: list[tuple[int, str]]):
    kb = InlineKeyboardBuilder()
    for kid, exp_short in keys_rows:
        kb.button(text=f"🔑 Ключ {kid} · до {exp_short}", callback_data=f"pick:key:{kid}")
    kb.button(text="➕ Создать новый ключ", callback_data="pick:new")
    kb.button(text="⬅️ Главное меню", callback_data="nav:main")
    kb.adjust(1)
    return kb.as_markup()

# Экран "Мои ключи" — выбор ключа для инструкции
def kb_pick_key_for_my(keys_rows: list[tuple[int, str]]):
    kb = InlineKeyboardBuilder()
    for kid, exp_short in keys_rows:
        kb.button(text=f"🔑 Ключ {kid} · до {exp_short}", callback_data=f"info:key:{kid}")
    kb.button(text="⬅️ Главное меню", callback_data="nav:main")
    kb.adjust(1)
    return kb.as_markup()

# Экран инструкции для одного ключа
def kb_key_info(connect_url: str, sub_url: str):
    kb = InlineKeyboardBuilder()
    kb.button(text="📲 Happ Android (Google Play)", url=HAPP_ANDROID)
    kb.button(text="🍎 Happ iOS (App Store)", url=HAPP_IOS)
    kb.button(text="🌐 Официальный сайт Happ", url=HAPP_SITE)
    kb.button(text="🔌 Подключиться", url=connect_url)   # happ://add/https://...
    kb.button(text="⬅️ Назад к ключам", callback_data="nav:keys")
    kb.button(text="⬅️ Главное меню", callback_data="nav:main")
    kb.adjust(1, 1, 1, 1, 1, 1, 1)
    return kb.as_markup()

# --- backward compatibility ---
# старый handlers.py импортировал kb_pick_key
def kb_pick_key(keys_rows):
    # по умолчанию пусть ведёт на сценарий "Купить/Продлить"
    return kb_pick_key_for_buy(keys_rows)

# ====== NEW: My Keys flow (instruction) ======

def kb_my_keys_list(keys_rows: list[tuple[int, str]]):
    """
    keys_rows: [(key_id, exp_short), ...]
    callback -> my:key:<id>
    """
    kb = InlineKeyboardBuilder()
    for kid, exp_short in keys_rows:
        kb.button(text=f"🔑 Ключ {kid} · до {exp_short}", callback_data=f"my:key:{kid}")
    kb.button(text="⬅️ Главное меню", callback_data="nav:main")
    kb.adjust(1)
    return kb.as_markup()

def kb_my_key_info(connect_url: str):
    kb = InlineKeyboardBuilder()
    kb.button(text="📲 Happ Android (Google Play)", url=HAPP_ANDROID)
    kb.button(text="🍎 Happ iOS (App Store)", url=HAPP_IOS)
    kb.button(text="🌐 Официальный сайт Happ", url=HAPP_SITE)
    kb.button(text="🔌 Подключиться", url=connect_url)
    kb.button(text="⬅️ Назад к ключам", callback_data="my:back")
    kb.button(text="⬅️ Главное меню", callback_data="nav:main")
    kb.adjust(1, 1, 1, 1, 1, 1)
    return kb.as_markup()
