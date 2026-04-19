import sqlite3
import os
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

# কনফিগারেশন
TOKEN = os.getenv('TOKEN', 'YOUR_BOT_TOKEN_HERE')
ADMIN_ID = int(os.getenv('ADMIN_ID', 7603707130))
  # আপনার আইডি এখানে দিন

# ডাটাবেস সেটআপ
def init_db():
    conn = sqlite3.connect('bot_data.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, balance REAL)''')
    c.execute('''CREATE TABLE IF NOT EXISTS stocks (id INTEGER PRIMARY KEY AUTOINCREMENT, pkg_id TEXT, key_val TEXT)''')
    conn.commit()
    conn.close()

def get_balance(user_id):
    conn = sqlite3.connect('bot_data.db')
    c = conn.cursor()
    c.execute('SELECT balance FROM users WHERE user_id = ?', (user_id,))
    res = c.fetchone()
    conn.close()
    return res[0] if res else 0

def update_balance(user_id, amount):
    conn = sqlite3.connect('bot_data.db')
    c = conn.cursor()
    c.execute('INSERT OR REPLACE INTO users (user_id, balance) VALUES (?, ?)', (user_id, amount))
    conn.commit()
    conn.close()

PACKAGES = {
    "pkg_7": {"name": "7 Days", "price": 300},
    "pkg_15": {"name": "15 Days", "price": 500},
    "pkg_31": {"name": "31 Days", "price": 900}
}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    balance = get_balance(user_id)
    
    keyboard = [
        [InlineKeyboardButton("📦 Normal Package", callback_data='get_key')],
        [InlineKeyboardButton("💰 My Balance", callback_data='check_balance')]
    ]
    if user_id == ADMIN_ID:
        keyboard.append([InlineKeyboardButton("⚙️ Admin Panel", callback_data='admin_panel')])

    await update.message.reply_text(f"স্বাগতম! আপনার ব্যালেন্স: {balance} TK", reply_markup=InlineKeyboardMarkup(keyboard))

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    data = query.data
    await query.answer()

    conn = sqlite3.connect('bot_data.db')
    c = conn.cursor()

    if data == 'get_key':
        buttons = []
        for pid, info in PACKAGES.items():
            c.execute('SELECT COUNT(*) FROM stocks WHERE pkg_id = ?', (pid,))
            stock_count = c.fetchone()[0]
            buttons.append([InlineKeyboardButton(f"{info['name']} - {info['price']} TK ({stock_count})", callback_data=f"buy_{pid}")])
        buttons.append([InlineKeyboardButton("⬅️ Back", callback_data='back_home')])
        await query.edit_message_text("প্যাকেজ নির্বাচন করুন:", reply_markup=InlineKeyboardMarkup(buttons))

    elif data.startswith('buy_pkg_'):
        pid = data.replace('buy_', '')
        price = PACKAGES[pid]['price']
        balance = get_balance(user_id)

        c.execute('SELECT id, key_val FROM stocks WHERE pkg_id = ? LIMIT 1', (pid,))
        stock = c.fetchone()

        if not stock:
            await query.edit_message_text("❌ আউট অফ স্টক!")
        elif balance < price:
            await query.edit_message_text("❌ পর্যাপ্ত ব্যালেন্স নেই!")
        else:
            new_bal = balance - price
            update_balance(user_id, new_bal)
            c.execute('DELETE FROM stocks WHERE id = ?', (stock[0],))
            conn.commit()
            await query.edit_message_text(f"✅ সফল!\nKey: `{stock[1]}`\nবাকি ব্যালেন্স: {new_bal} TK", parse_mode='Markdown')

    elif data == 'back_home':
        await query.edit_message_text("মূল মেনু", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("📦 Get Key", callback_data='get_key')]]))
    
    conn.close()

async def add_key(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    try:
        pid, keys = context.args[0], context.args[1].split(',')
        conn = sqlite3.connect('bot_data.db')
        for k in keys:
            conn.execute('INSERT INTO stocks (pkg_id, key_val) VALUES (?, ?)', (pid, k.strip()))
        conn.commit()
        conn.close()
        await update.message.reply_text(f"✅ {len(keys)}টি কী যোগ হয়েছে।")
    except:
        await update.message.reply_text("ব্যবহার: /add pkg_7 key1,key2")

def main():
    init_db()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("add", add_key))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.run_polling()

if __name__ == '__main__':
    main()
