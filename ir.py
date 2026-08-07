import os
import sys
import telebot
from telebot import types
import requests

BOT_TOKEN = "8382000494:AAG1WQ2yjeWvBlf0RMOzAGXZC7AXKYZBgEw"
GROQ_API_KEY = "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"
ADMIN_ID = 8105998916

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

user_support_state = {}
admin_active_chats = {}

SYSTEM_PROMPT = """
أنت بوت دعم فني ذكي واسمك "بوت الدعم".
مهمتك مساعدة المستخدمين والإجابة على استفساراتهم ومشاكلهم المتعلقة بـ:
1. "بوت النشر التلقائي": مشاكل التوكن، القنوات، الأوقات، وصلاحيات الأدمن.
2. "بوت الاستضافة": رفع ملفات Python (.py)، تشغيل الملفات، التيرمنال، واستهلاك النقاط أو اشتراك VIP.

تكلم بلغة عربية لطيفة ومباشرة.
إذا كانت مشكلة المستخدم معقدة جداً أو لا يمكنك حلها، أنصحه بالضغط على زر "طلب إنسان 👤" ليتم تحويله للمطور مباشرة.
"""

def get_groq_response(user_message):
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message}
        ],
        "temperature": 0.7
    }
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=15)
        if response.status_code == 200:
            return response.json()['choices'][0]['message']['content']
        else:
            return "عذراً تقبرني، حدث خطأ في الاتصال بالذكاء الاصطناعي. يمكنك استخدام زر 'طلب إنسان 👤' للمساعدة."
    except Exception as e:
        return "عذراً، الخدمة مشغولة حالياً. يرجى الضغط على 'طلب إنسان 👤' للتواصل مع الدعم البشري."

@bot.message_handler(commands=['start'])
def start_cmd(message):
    user_id = message.from_user.id
    user_support_state[user_id] = False
    
    welcome_text = (
        f"أهلاً بك <b>{message.from_user.first_name}</b> في <b>بوت الدعم الفني</b> 🎧\n\n"
        "أنا هنا لمساعدتك في حل أي مشكلة تواجهك بخصوص:\n"
        "• <b>بوت النشر التلقائي</b> 📢\n"
        "• <b>بوت الاستضافة</b> 🚀\n\n"
        "اكتب مشكلتك بمسج عادي وسأجيبك فوراً، أو اضغط على الزر أدناه للتحويل إلى الدعم البشري مباشر!"
    )
    
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("طلب إنسان 👤", callback_data="request_human", style="danger"))
    
    bot.send_message(message.chat.id, welcome_text, reply_markup=kb)

@bot.callback_query_handler(func=lambda call: call.data == "request_human")
def request_human_callback(call):
    user_id = call.from_user.id
    user_name = call.from_user.first_name
    username = f"@{call.from_user.username}" if call.from_user.username else "لا يوجد"
    
    user_support_state[user_id] = True
    
    bot.answer_callback_query(call.id, "تم إرسال طلبك للدعم البشري!")
    
    bot.edit_message_text(
        "🙋‍♀️ <b>تم طلب الدعم البشري بنجاح!</b>\n\nتم إشعار المطور، يرجى كتابة تفاصيل مشكلتك هنا وسيرد عليك الدعم في أقرب وقت.",
        call.message.chat.id,
        call.message.message_id
    )
    
    admin_markup = types.InlineKeyboardMarkup()
    admin_markup.add(types.InlineKeyboardButton("💬 التحدث مع المستخدم", callback_data=f"reply_user_{user_id}", style="success"))
    
    admin_text = (
        f"🚨 <b>طلب دعم بشري جديد!</b>\n\n"
        f"👤 المستخدم: <b>{user_name}</b> ({username})\n"
        f"🆔 الآيدي: <code>{user_id}</code>\n\n"
        f"اضغطي على الزر أدناه لبدء المحادثة معه مباشرة."
    )
    
    bot.send_message(ADMIN_ID, admin_text, reply_markup=admin_markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("reply_user_"))
def admin_start_reply(call):
    target_user_id = int(call.data.split("_")[2])
    admin_active_chats[call.from_user.id] = target_user_id
    
    bot.answer_callback_query(call.id, "تم ربط المحادثة!")
    bot.send_message(
        call.message.chat.id,
        f"✅ <b>أنتِ الآن بحوار مباشر مع المستخدم (<code>{target_user_id}</code>).</b>\n"
        f"أي رسالة ترسلينها الآن ستصل للمستخدم مباشرة.\n"
        f"لإنهاء المحادثة اكتبي الأمر: <code>/end</code>"
    )
    
    bot.send_message(target_user_id, "🎧 <b>انضم الدعم البشري إلى المحادثة الآن! يمكنك كتابة رسالتك مباشرة.</b>")

@bot.message_handler(commands=['end'])
def end_support_chat(message):
    admin_id = message.from_user.id
    if admin_id in admin_active_chats:
        user_id = admin_active_chats[admin_id]
        user_support_state[user_id] = False
        del admin_active_chats[admin_id]
        
        bot.send_message(admin_id, "✅ تم إنهاء المحادثة مع المستخدم.")
        bot.send_message(user_id, "🛑 تم إنهاء جلسة الدعم البشري. يمكنك الاستمرار بالاستفسار من البوت الذكي بأي وقت!")
    else:
        bot.send_message(admin_id, "❌ لستِ في أي محادثة نشطة حالياً.")

@bot.message_handler(func=lambda message: True)
def handle_all_messages(message):
    user_id = message.from_user.id
    
    if user_id == ADMIN_ID and user_id in admin_active_chats:
        target_user = admin_active_chats[user_id]
        try:
            bot.copy_message(target_user, message.chat.id, message.message_id)
        except Exception as e:
            bot.send_message(ADMIN_ID, f"❌ فشل إرسال الرسالة للمستخدم: {e}")
        return

    if user_support_state.get(user_id, False):
        bot.send_message(
            ADMIN_ID,
            f"📩 <b>رسالة من المستخدم (<code>{user_id}</code>):</b>\n\n{message.text}"
        )
        bot.reply_to(message, "⏳ تم إرسال رسالتك للدعم، يرجى انتظار الرد...")
        return

    bot.send_chat_action(message.chat.id, 'typing')
    ai_reply = get_groq_response(message.text)
    
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("طلب إنسان 👤", callback_data="request_human", style="danger"))
    
    bot.reply_to(message, ai_reply, reply_markup=kb)

if __name__ == "__main__":
    print("=" * 30)
    print("🤖 بوت الدعم الفني يعمل الآن بنجاح مع Groq API!")
    print("=" * 30)
    bot.infinity_polling(timeout=60, long_polling_timeout=60)
