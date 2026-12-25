import os
from flask import Flask, request
import requests

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")
SYSTEM = open("prompt.txt", encoding="utf-8").read()

app = Flask(__name__)
session = requests.Session()
history = {}
MAX_HISTORY = 10
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"

def gemini_reply(chat_id, user_text):
    user_history = history.setdefault(chat_id, [])
    # نبني المحادثة كنص واحد
    chat_text = SYSTEM + "\n\n"
    for m in user_history:
        role = "المستخدم" if m["role"] == "user" else "المساعد"
        chat_text += f"{role}: {m['content']}\n"
    chat_text += f"المستخدم: {user_text}\nالمساعد:"

    r = session.post(
        f"{GEMINI_URL}?key={GEMINI_KEY}",
        headers={"Content-Type": "application/json"},
        json={"contents": [{"parts": [{"text": chat_text}]}], "generationConfig": {"temperature": 0.7, "maxOutputTokens": 1500}},
        timeout=30,
    )
    r.raise_for_status()
    reply = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    user_history.append({"role": "user", "content": user_text})
    user_history.append({"role": "assistant", "content": reply})
    history[chat_id] = user_history[-MAX_HISTORY*2:]
    return reply

@app.route("/", methods=["POST"])
def webhook():
    data = request.get_json()
    if "message" in data and "text" in data["message"]:
        chat_id = data["message"]["chat"]["id"]
        text = data["message"]["text"]
        try:
            reply = gemini_reply(chat_id, text)
        except Exception as e:
            print("Gemini error:", e)
            reply = "صار خطأ، حاول مرة ثانية"
        session.post(f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage", json={"chat_id": chat_id, "text": reply})
    return "ok"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
