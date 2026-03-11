import os
import json
import time
import telebot
from telebot import types

# =========================
# ENV CONFIG
# =========================
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_IDS_RAW = os.getenv("ADMIN_IDS", "").strip()

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN is missing in environment variables.")

if not ADMIN_IDS_RAW:
    raise ValueError("ADMIN_IDS is missing in environment variables.")

ADMIN_IDS = []
for x in ADMIN_IDS_RAW.split(","):
    x = x.strip()
    if x.isdigit():
        ADMIN_IDS.append(int(x))

if not ADMIN_IDS:
    raise ValueError("No valid ADMIN_IDS found.")

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

DATA_FILE = "data.json"
ORDERS_FILE = "orders.json"

# =========================
# JSON HELPERS
# =========================
def load_json(path, default):
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(default, f, ensure_ascii=False, indent=2)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def default_data():
    return {
        "payment_name": "KPay / WavePay",
        "payment_number": "09xxxxxxxxx",
        "packages": [
            {"id": 1, "name": "86 Diamonds", "price": "4500 Ks"},
            {"id": 2, "name": "172 Diamonds", "price": "9000 Ks"},
            {"id": 3, "name": "257 Diamonds", "price": "13500 Ks"}
        ]
    }

def default_orders():
    return []

data = load_json(DATA_FILE, default_data())
orders = load_json(ORDERS_FILE, default_orders())

# user states
user_states = {}

# =========================
# UTIL
# =========================
def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

def get_package_by_id(pkg_id: int):
    for pkg in data["packages"]:
        if pkg["id"] == pkg_id:
            return pkg
    return None

def next_package_id():
    if not data["packages"]:
        return 1
    return max(p["id"] for p in data["packages"]) + 1

def next_order_id():
    if not orders:
        return 1
    return max(o["order_id"] for o in orders) + 1

def main_menu():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("💎 Diamonds Shop", "📦 My Orders")
    kb.row("ℹ️ About", "📞 Support")
    return kb

def admin_menu():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("➕ Add Package", "✏️ Edit Package")
    kb.row("🗑 Delete Package", "💳 Edit Payment")
    kb.row("📦 View Orders", "👤 User Menu")
    return kb

def back_menu():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("⬅️ Back", "🏠 Home")
    return kb

def packages_inline():
    kb = types.InlineKeyboardMarkup()
    for pkg in data["packages"]:
        kb.add(
            types.InlineKeyboardButton(
                text=f"{pkg['name']} - {pkg['price']}",
                callback_data=f"buy_{pkg['id']}"
            )
        )
    return kb

def package_manage_inline(prefix):
    kb = types.InlineKeyboardMarkup()
    for pkg in data["packages"]:
        kb.add(
            types.InlineKeyboardButton(
                text=f"{pkg['name']} - {pkg['price']}",
                callback_data=f"{prefix}_{pkg['id']}"
            )
        )
    return kb

def admin_order_inline(order_id):
    kb = types.InlineKeyboardMarkup()
    kb.row(
        types.InlineKeyboardButton("✅ Approve", callback_data=f"approve_{order_id}"),
        types.InlineKeyboardButton("❌ Reject", callback_data=f"reject_{order_id}")
    )
    return kb

# =========================
# COMMANDS
# =========================
@bot.message_handler(commands=["start"])
def start_cmd(message):
    user_states.pop(message.from_user.id, None)
    text = (
        "👋 <b>Welcome to MLBB Diamonds Bot</b>\n\n"
        "ဒီ bot ကနေ package ရွေးပြီး order တင်နိုင်ပါတယ်။\n"
        "Package → MLBB ID → Payment → Screenshot → Admin Confirm"
    )

    if is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            text + "\n\n🔐 <b>You are Admin</b>",
            reply_markup=admin_menu()
        )
    else:
        bot.send_message(message.chat.id, text, reply_markup=main_menu())

# =========================
# BASIC MENUS
# =========================
@bot.message_handler(func=lambda m: m.text == "🏠 Home")
def home_btn(message):
    user_states.pop(message.from_user.id, None)
    if is_admin(message.from_user.id):
        bot.send_message(message.chat.id, "🏠 Admin Home", reply_markup=admin_menu())
    else:
        bot.send_message(message.chat.id, "🏠 Main Menu", reply_markup=main_menu())

@bot.message_handler(func=lambda m: m.text == "⬅️ Back")
def back_btn(message):
    user_states.pop(message.from_user.id, None)
    if is_admin(message.from_user.id):
        bot.send_message(message.chat.id, "⬅️ Back to Admin Menu", reply_markup=admin_menu())
    else:
        bot.send_message(message.chat.id, "⬅️ Back to Main Menu", reply_markup=main_menu())

@bot.message_handler(func=lambda m: m.text == "👤 User Menu" and is_admin(m.from_user.id))
def user_menu_btn(message):
    user_states.pop(message.from_user.id, None)
    bot.send_message(message.chat.id, "👤 User Menu", reply_markup=main_menu())

# =========================
# USER FLOW
# =========================
@bot.message_handler(func=lambda m: m.text == "💎 Diamonds Shop")
def diamonds_shop(message):
    if not data.get("payment_number", "").strip():
        bot.send_message(message.chat.id, "❌ Payment number မသတ်မှတ်ရသေးပါ။ Admin ကိုဆက်သွယ်ပါ။")
        return

    if not data.get("packages"):
        bot.send_message(message.chat.id, "❌ Package မရှိသေးပါ။")
        return

    bot.send_message(message.chat.id, "💎 <b>Choose Package</b>", reply_markup=types.ReplyKeyboardRemove())
    bot.send_message(message.chat.id, "အောက်က package တစ်ခုရွေးပါ။", reply_markup=packages_inline())

@bot.message_handler(func=lambda m: m.text == "📦 My Orders")
def my_orders(message):
    my = [o for o in orders if o["user_id"] == message.from_user.id]
    if not my:
        bot.send_message(message.chat.id, "📭 သင့်မှာ order မရှိသေးပါ။", reply_markup=main_menu())
        return

    text = "📦 <b>My Orders</b>\n\n"
    for o in my[-10:][::-1]:
        text += (
            f"Order #{o['order_id']}\n"
            f"Package: {o['package_name']}\n"
            f"MLBB ID: {o['mlbb_id']}\n"
            f"Status: {o['status']}\n\n"
        )

    bot.send_message(message.chat.id, text, reply_markup=main_menu())

@bot.message_handler(func=lambda m: m.text == "ℹ️ About")
def about_btn(message):
    text = (
        "ℹ️ <b>About This Bot</b>\n\n"
        "ဒီ bot က MLBB Diamonds order တင်ဖို့ရေးထားတာပါ။\n"
        "Screenshot ပို့ပြီး admin confirm လုပ်ပေးမှာဖြစ်ပါတယ်။"
    )
    bot.send_message(message.chat.id, text, reply_markup=main_menu())

@bot.message_handler(func=lambda m: m.text == "📞 Support")
def support_btn(message):
    bot.send_message(
        message.chat.id,
        "📞 Support လိုအပ်ရင် admin ကို ဆက်သွယ်ပါ။",
        reply_markup=main_menu()
    )

# =========================
# ADMIN FLOW
# =========================
@bot.message_handler(func=lambda m: m.text == "➕ Add Package" and is_admin(m.from_user.id))
def add_package_start(message):
    user_states[message.from_user.id] = {"step": "admin_add_package_name"}
    bot.send_message(
        message.chat.id,
        "➕ Package name ပို့ပါ\nဥပမာ - 86 Diamonds",
        reply_markup=back_menu()
    )

@bot.message_handler(func=lambda m: m.text == "✏️ Edit Package" and is_admin(m.from_user.id))
def edit_package_start(message):
    if not data["packages"]:
        bot.send_message(message.chat.id, "❌ Package မရှိသေးပါ။", reply_markup=admin_menu())
        return

    bot.send_message(message.chat.id, "✏️ Edit လုပ်မယ့် package ကိုရွေးပါ။", reply_markup=types.ReplyKeyboardRemove())
    bot.send_message(message.chat.id, "ရွေးပါ:", reply_markup=package_manage_inline("editpkg"))

@bot.message_handler(func=lambda m: m.text == "🗑 Delete Package" and is_admin(m.from_user.id))
def delete_package_start(message):
    if not data["packages"]:
        bot.send_message(message.chat.id, "❌ Package မရှိသေးပါ။", reply_markup=admin_menu())
        return

    bot.send_message(message.chat.id, "🗑 Delete လုပ်မယ့် package ကိုရွေးပါ။", reply_markup=types.ReplyKeyboardRemove())
    bot.send_message(message.chat.id, "ရွေးပါ:", reply_markup=package_manage_inline("delpkg"))

@bot.message_handler(func=lambda m: m.text == "💳 Edit Payment" and is_admin(m.from_user.id))
def edit_payment_start(message):
    user_states[message.from_user.id] = {"step": "admin_edit_payment_number"}
    text = (
        "💳 <b>Edit Payment Info</b>\n\n"
        f"Current Payment Name: {data.get('payment_name', '-')}\n"
        f"Current Payment Number: {data.get('payment_number', '-')}\n\n"
        "အသစ် payment number ပို့ပါ။"
    )
    bot.send_message(message.chat.id, text, reply_markup=back_menu())

@bot.message_handler(func=lambda m: m.text == "📦 View Orders" and is_admin(m.from_user.id))
def view_orders(message):
    if not orders:
        bot.send_message(message.chat.id, "📭 Order မရှိသေးပါ။", reply_markup=admin_menu())
        return

    text = "📦 <b>Latest Orders</b>\n\n"
    for o in orders[-15:][::-1]:
        text += (
            f"Order #{o['order_id']} | {o['status']}\n"
            f"User: {o.get('username', 'No username')} ({o['user_id']})\n"
            f"Package: {o['package_name']}\n"
            f"MLBB ID: {o['mlbb_id']}\n\n"
        )

    bot.send_message(message.chat.id, text, reply_markup=admin_menu())

# =========================
# CALLBACKS
# =========================
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    user_id = call.from_user.id

    # BUY PACKAGE
    if call.data.startswith("buy_"):
        pkg_id = int(call.data.split("_")[1])
        pkg = get_package_by_id(pkg_id)
        if not pkg:
            bot.answer_callback_query(call.id, "Package not found")
            return

        user_states[user_id] = {
            "step": "await_mlbb_id",
            "package_id": pkg_id
        }

        bot.send_message(
            call.message.chat.id,
            f"📦 Selected Package: <b>{pkg['name']}</b>\n"
            f"💰 Price: <b>{pkg['price']}</b>\n\n"
            "🎮 MLBB ID ထည့်ပါ။",
            reply_markup=back_menu()
        )
        bot.answer_callback_query(call.id, "Package selected")

    # EDIT PACKAGE
    elif call.data.startswith("editpkg_") and is_admin(user_id):
        pkg_id = int(call.data.split("_")[1])
        pkg = get_package_by_id(pkg_id)
        if not pkg:
            bot.answer_callback_query(call.id, "Package not found")
            return

        user_states[user_id] = {
            "step": "admin_edit_package_name",
            "package_id": pkg_id
        }

        bot.send_message(
            call.message.chat.id,
            f"✏️ Current Name: {pkg['name']}\n"
            f"Current Price: {pkg['price']}\n\n"
            "အသစ် package name ပို့ပါ။",
            reply_markup=back_menu()
        )
        bot.answer_callback_query(call.id, "Editing package")

    # DELETE PACKAGE
    elif call.data.startswith("delpkg_") and is_admin(user_id):
        pkg_id = int(call.data.split("_")[1])
        pkg = get_package_by_id(pkg_id)
        if not pkg:
            bot.answer_callback_query(call.id, "Package not found")
            return

        data["packages"] = [p for p in data["packages"] if p["id"] != pkg_id]
        save_json(DATA_FILE, data)

        bot.send_message(
            call.message.chat.id,
            f"🗑 Package deleted:\n{pkg['name']} - {pkg['price']}",
            reply_markup=admin_menu()
        )
        bot.answer_callback_query(call.id, "Deleted")

    # APPROVE ORDER
    elif call.data.startswith("approve_") and is_admin(user_id):
        order_id = int(call.data.split("_")[1])
        order = next((o for o in orders if o["order_id"] == order_id), None)
        if not order:
            bot.answer_callback_query(call.id, "Order not found")
            return

        order["status"] = "Approved ✅"
        save_json(ORDERS_FILE, orders)

        try:
            bot.send_message(
                order["user_id"],
                f"✅ <b>Your order #{order_id} is approved.</b>\n\n"
                f"Package: {order['package_name']}\n"
                f"MLBB ID: {order['mlbb_id']}"
            )
        except Exception:
            pass

        try:
            bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
        except Exception:
            pass

        bot.answer_callback_query(call.id, "Approved")

    # REJECT ORDER
    elif call.data.startswith("reject_") and is_admin(user_id):
        order_id = int(call.data.split("_")[1])
        order = next((o for o in orders if o["order_id"] == order_id), None)
        if not order:
            bot.answer_callback_query(call.id, "Order not found")
            return

        order["status"] = "Rejected ❌"
        save_json(ORDERS_FILE, orders)

        try:
            bot.send_message(
                order["user_id"],
                f"❌ <b>Your order #{order_id} was rejected.</b>\n\n"
                "Screenshot သို့မဟုတ် အချက်အလက်ကို ပြန်စစ်ပြီး ထပ်ပို့ပါ။"
            )
        except Exception:
            pass

        try:
            bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
        except Exception:
            pass

        bot.answer_callback_query(call.id, "Rejected")

# =========================
# PHOTO HANDLER
# =========================
@bot.message_handler(content_types=["photo"])
def photo_handler(message):
    state = user_states.get(message.from_user.id)
    if not state or state.get("step") != "await_screenshot":
        return

    pkg = get_package_by_id(state["package_id"])
    if not pkg:
        bot.send_message(message.chat.id, "❌ Package not found.", reply_markup=main_menu())
        user_states.pop(message.from_user.id, None)
        return

    order_id = next_order_id()
    username = message.from_user.username or "No username"

    order = {
        "order_id": order_id,
        "user_id": message.from_user.id,
        "username": username,
        "package_id": state["package_id"],
        "package_name": pkg["name"],
        "price": pkg["price"],
        "mlbb_id": state["mlbb_id"],
        "status": "Pending Screenshot Review",
        "created_at": int(time.time()),
        "photo_file_id": message.photo[-1].file_id
    }

    orders.append(order)
    save_json(ORDERS_FILE, orders)

    caption = (
        f"📥 <b>New Order #{order_id}</b>\n\n"
        f"User: @{username}\n"
        f"User ID: <code>{message.from_user.id}</code>\n"
        f"Package: {pkg['name']}\n"
        f"Price: {pkg['price']}\n"
        f"MLBB ID: <code>{state['mlbb_id']}</code>\n"
        f"Status: {order['status']}"
    )

    for admin_id in ADMIN_IDS:
        try:
            bot.send_photo(
                admin_id,
                message.photo[-1].file_id,
                caption=caption,
                reply_markup=admin_order_inline(order_id)
            )
        except Exception as e:
            print("Admin photo notify error:", e)

    bot.send_message(
        message.chat.id,
        f"✅ Order submitted successfully!\n\n"
        f"Order #{order_id}\n"
        f"Package: {pkg['name']}\n"
        f"MLBB ID: {state['mlbb_id']}\n"
        f"Status: Pending Screenshot Review",
        reply_markup=main_menu()
    )

    user_states.pop(message.from_user.id, None)

# =========================
# TEXT STATE ROUTER
# =========================
@bot.message_handler(func=lambda m: True, content_types=["text"])
def state_router(message):
    user_id = message.from_user.id
    text = message.text.strip()
    state = user_states.get(user_id)

    if not state:
        if is_admin(user_id):
            bot.send_message(message.chat.id, "Menu ကိုအသုံးပြုပါ။", reply_markup=admin_menu())
        else:
            bot.send_message(message.chat.id, "Menu ကိုအသုံးပြုပါ။", reply_markup=main_menu())
        return

    step = state.get("step")

    # USER: MLBB ID
    if step == "await_mlbb_id":
        if len(text) < 3:
            bot.send_message(message.chat.id, "❌ MLBB ID မှန်ကန်စွာထည့်ပါ။", reply_markup=back_menu())
            return

        state["mlbb_id"] = text
        state["step"] = "await_screenshot"
        user_states[user_id] = state

        pkg = get_package_by_id(state["package_id"])
        if not pkg:
            bot.send_message(message.chat.id, "❌ Package not found.", reply_markup=main_menu())
            user_states.pop(user_id, None)
            return

        payment_number = data.get("payment_number", "").strip()
        payment_name = data.get("payment_name", "").strip()

        if not payment_number:
            bot.send_message(message.chat.id, "❌ Payment number မသတ်မှတ်ရသေးပါ။", reply_markup=main_menu())
            user_states.pop(user_id, None)
            return

        msg = (
            f"💳 <b>Payment Instruction</b>\n\n"
            f"Package: {pkg['name']}\n"
            f"Price: {pkg['price']}\n"
            f"MLBB ID: <code>{state['mlbb_id']}</code>\n\n"
            f"Payment Name: {payment_name}\n"
            f"Payment Number: <code>{payment_number}</code>\n\n"
            "ငွေလွှဲပြီး screenshot photo ပို့ပါ။\n"
            "<b>Screenshot မပို့ရင် order မတင်နိုင်ပါ။</b>"
        )
        bot.send_message(message.chat.id, msg, reply_markup=back_menu())
        return

    # ADMIN: ADD PACKAGE
    if step == "admin_add_package_name" and is_admin(user_id):
        if not text:
            bot.send_message(message.chat.id, "❌ Package name မဖြစ်မနေထည့်ရပါမယ်။", reply_markup=back_menu())
            return
        state["new_package_name"] = text
        state["step"] = "admin_add_package_price"
        user_states[user_id] = state
        bot.send_message(message.chat.id, "💰 Package price ပို့ပါ။\nဥပမာ - 4500 Ks", reply_markup=back_menu())
        return

    if step == "admin_add_package_price" and is_admin(user_id):
        pkg_name = state.get("new_package_name", "").strip()
        price = text.strip()

        if not pkg_name or not price:
            bot.send_message(message.chat.id, "❌ Package name နဲ့ price မဖြစ်မနေထည့်ရပါမယ်။", reply_markup=back_menu())
            return

        new_pkg = {
            "id": next_package_id(),
            "name": pkg_name,
            "price": price
        }
        data["packages"].append(new_pkg)
        save_json(DATA_FILE, data)

        user_states.pop(user_id, None)
        bot.send_message(
            message.chat.id,
            f"✅ Package added\n\n{new_pkg['name']} - {new_pkg['price']}",
            reply_markup=admin_menu()
        )
        return

    # ADMIN: EDIT PACKAGE
    if step == "admin_edit_package_name" and is_admin(user_id):
        if not text:
            bot.send_message(message.chat.id, "❌ Package name မဖြစ်မနေထည့်ရပါမယ်။", reply_markup=back_menu())
            return
        state["edited_package_name"] = text
        state["step"] = "admin_edit_package_price"
        user_states[user_id] = state
        bot.send_message(message.chat.id, "💰 အသစ် price ပို့ပါ။", reply_markup=back_menu())
        return

    if step == "admin_edit_package_price" and is_admin(user_id):
        pkg_id = state.get("package_id")
        pkg = get_package_by_id(pkg_id)

        if not pkg:
            bot.send_message(message.chat.id, "❌ Package not found.", reply_markup=admin_menu())
            user_states.pop(user_id, None)
            return

        new_name = state.get("edited_package_name", "").strip()
        new_price = text.strip()

        if not new_name or not new_price:
            bot.send_message(message.chat.id, "❌ Package name နဲ့ price မဖြစ်မနေထည့်ရပါမယ်။", reply_markup=back_menu())
            return

        pkg["name"] = new_name
        pkg["price"] = new_price
        save_json(DATA_FILE, data)

        user_states.pop(user_id, None)
        bot.send_message(
            message.chat.id,
            f"✅ Package updated\n\n{pkg['name']} - {pkg['price']}",
            reply_markup=admin_menu()
        )
        return

    # ADMIN: EDIT PAYMENT NUMBER
    if step == "admin_edit_payment_number" and is_admin(user_id):
        if not text:
            bot.send_message(message.chat.id, "❌ Payment number မဖြစ်မနေထည့်ရပါမယ်။", reply_markup=back_menu())
            return

        state["new_payment_number"] = text
        state["step"] = "admin_edit_payment_name"
        user_states[user_id] = state
        bot.send_message(message.chat.id, "💳 Payment name/type ပို့ပါ။\nဥပမာ - KPay / WavePay", reply_markup=back_menu())
        return

    if step == "admin_edit_payment_name" and is_admin(user_id):
        payment_name = text.strip()
        payment_number = state.get("new_payment_number", "").strip()

        if not payment_name or not payment_number:
            bot.send_message(message.chat.id, "❌ Payment name နဲ့ payment number မဖြစ်မနေထည့်ရပါမယ်။", reply_markup=back_menu())
            return

        data["payment_name"] = payment_name
        data["payment_number"] = payment_number
        save_json(DATA_FILE, data)

        user_states.pop(user_id, None)
        bot.send_message(
            message.chat.id,
            f"✅ Payment info updated\n\n"
            f"Payment Name: {payment_name}\n"
            f"Payment Number: {payment_number}",
            reply_markup=admin_menu()
        )
        return

# =========================
# RUN
# =========================
print("Bot is running...")
bot.infinity_polling(skip_pending=True, timeout=30, long_polling_timeout=30)
