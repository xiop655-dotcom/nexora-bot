import os
from flask import Flask, request
import requests

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
GROQ_KEY = os.getenv("GROQ_API_KEY")
SYSTEM = open("prompt.txt", encoding="utf-8").read()

app = Flask(__name__)
session = requests.Session()
history = {}
MAX_HISTORY = 10
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

def groq_reply(chat_id, user_text):
    user_history = history.setdefault(chat_id, [])
    messages = [{"role": "system", "content": SYSTEM}] + user_history + [{"role": "user", "content": user_text}]
    r = session.post(
        GROQ_URL,
        headers={"Authorization": f"Bearer {GROQ_KEY}", "Content-Type": "application/json"},
        json={"model": "llama-3.3-120b-versatile",
 "messages": messages, "temperature": 0.7, "max_tokens": 1500},
        timeout=30,
    )
    r.raise_for_status()
    reply = r.json()["choices"][0]["message"]["content"].strip()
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
            reply = groq_reply(chat_id, text)
        except Exception as e:
            print("Groq error:", e)
            reply = "صار خطأ، حاول مرة ثانية"
        session.post(f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage", json={"chat_id": chat_id, "text": reply})
    return "ok"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
