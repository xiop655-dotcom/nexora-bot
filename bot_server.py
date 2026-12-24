import os
import time
import requests

TOKEN = os.getenv("TELEGRAM_TOKEN")
GROQ_KEY = os.getenv("GROQ_API_KEY")

if not TOKEN or not GROQ_KEY:
    raise RuntimeError("تأكد من ضبط TELEGRAM_TOKEN و GROQ_API_KEY في متغيرات البيئة")

try:
    with open("prompt.txt", encoding="utf-8") as f:
        SYSTEM = f.read().strip() or "انت نكسورا، رد بلهجة كويتية."
except OSError:
    SYSTEM = "انت نكسورا، رد بلهجة كويتية."

TG_BASE = f"https://api.telegram.org/bot{TOKEN}"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

session = requests.Session()
history = {}  # chat_id -> list of messages
MAX_HISTORY = 10


def send_typing(chat_id):
    try:
        session.post(
            f"{TG_BASE}/sendChatAction",
            json={"chat_id": chat_id, "action": "typing"},
            timeout=10,
        )
    except Exception:
        pass


def send(chat_id, text):
    if not text:
        return
    for i in range(0, len(text), 4000):
        chunk = text[i : i + 4000]
        r = session.post(
            f"{TG_BASE}/sendMessage",
            json={"chat_id": chat_id, "text": chunk},
            timeout=20,
        )
        r.raise_for_status()


def groq_reply(chat_id, user_text):
    user_history = history.setdefault(chat_id, [])
    messages = [{"role": "system", "content": SYSTEM}, *user_history, {"role": "user", "content": user_text}]

    r = session.post(
        GROQ_URL,
        headers={
            "Authorization": f"Bearer {GROQ_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": "llama-3.3-70b-versatile",
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 500,
        },
        timeout=30,
    )
    r.raise_for_status()
    data = r.json()
    reply = data["choices"][0]["message"]["content"].strip()

    user_history.append({"role": "user", "content": user_text})
    user_history.append({"role": "assistant", "content": reply})
    history[chat_id] = user_history[-MAX_HISTORY * 2 :]
    return reply


print("بوت التلقرام شغال - سيرفر", flush=True)

offset = None
try:
    d = session.get(f"{TG_BASE}/getUpdates", params={"offset": -1, "timeout": 5}, timeout=15).json()
    if d.get("ok") and d.get("result"):
        offset = d["result"][-1]["update_id"] + 1
        print("تم مسح الرسايل القديمة", flush=True)
except Exception as e:
    print("خطأ التنظيف:", e, flush=True)

while True:
    try:
        resp = session.get(
            f"{TG_BASE}/getUpdates",
            params={"offset": offset, "timeout": 30},
            timeout=40,
        )
        resp.raise_for_status()
        d = resp.json()

        if not d.get("ok"):
            print("رد تيليجرام غير ناجح:", d, flush=True)
            time.sleep(3)
            continue

        for u in d.get("result", []):
            offset = u["update_id"] + 1
            msg = u.get("message") or u.get("edited_message") or {}
            text = (msg.get("text") or "").strip()
            chat_id = msg.get("chat", {}).get("id")

            if not text or not chat_id:
                continue

            if text == "/start":
                history.pop(chat_id, None)
                send(chat_id, "هلا فيك! انا نكسورا، شتبي؟")
                continue

            if text == "/reset":
                history.pop(chat_id, None)
                send(chat_id, "مسحت السجل، نبدأ من جديد.")
                continue

            send_typing(chat_id)
            try:
                reply = groq_reply(chat_id, text)
            except Exception as e:
                print("خطأ Groq:", e, flush=True)
                reply = "صار خطأ، حاول مرة ثانية"

            try:
                send(chat_id, reply)
            except Exception as e:
                print("خطأ إرسال تيليجرام:", e, flush=True)

    except Exception as e:
        print("خطأ الحلقة الرئيسية:", e, flush=True)
        time.sleep(3)
