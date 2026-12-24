
import os, requests, time, json
from flask import Flask
import threading
app = Flask(__name__)
@app.route("/")
def home():
    return "Bot is running"

def run_web():
    import os
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

TOKEN = os.getenv("TELEGRAM_TOKEN")
GROQ_KEY = os.getenv("GROQ_API_KEY")

try:
    with open("prompt.txt", encoding="utf-8") as f:
        SYSTEM = f.read()
except:
    SYSTEM = "انت نكسورا، رد بلهجة كويتية."

def groq_reply(user_text):
    r = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {GROQ_KEY}", "Content-Type": "application/json"},
        json={
            "model": "openai/gpt-oss-20b",
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": user_text}
            ],
            "temperature": 0.7,
            "max_tokens": 500
        },
        timeout=30
    )
    return r.json()["choices"][0]["message"]["content"]

def send(chat_id, text):
    requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        json={"chat_id": chat_id, "text": text}, timeout=20)

print("بوت التلقرام شغال - سيرفر", flush=True)
offset = None
# تنظيف الرسايل القديمة
try:
    d = requests.get(f"https://api.telegram.org/bot{TOKEN}/getUpdates", params={"offset": -1}, timeout=10).json()
    if d.get("result"):
        offset = d["result"][-1]["update_id"] + 1
        print("تم مسح الرسايل القديمة", flush=True)
except Exception as e:
    print("خطأ التنظيف:", e, flush=True)
threading.Thread(target=run_web, daemon=True).start()
while True:
    try:
        d = requests.get(f"https://api.telegram.org/bot{TOKEN}/getUpdates",
            params={"offset": offset, "timeout": 30}, timeout=35).json()
        for u in d.get("result", []):
            offset = u["update_id"] + 1
            msg = u.get("message", {})
            text = msg.get("text", "")
            chat_id = msg.get("chat", {}).get("id")
            if not text or not chat_id:
                continue
            if text == "/start":
                send(chat_id, "هلا فيك! انا نكسورا، شتبي؟")
                continue
            try:
                reply = groq_reply(text)
            except Exception as e:
                print("خطأ Groq:", e, flush=True)
                reply = "صار خطأ، حاول مرة ثانية"
            send(chat_id, reply)
    except Exception as e:
        print("خطأ:", e, flush=True)
        time.sleep(3)
