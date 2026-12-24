import os, requests, time, json, random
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

# الاسم الجديد + الشخصية الشعيطية
SYSTEM = "انت شعيطي، مساعد ذكي يتكلم لهجة شعيطية، قطاتك شعيطية، اسلوبك مضحك وشعيطي، ترد بسرعة، اسمك شعيطي، ولا تقول انك نكسورا ولا كويتي."

# ذاكرة
memory = {}
quiz = {}

def groq_reply(user_id, user_text):
    if user_id not in memory:
        memory[user_id] = []
    memory[user_id].append({"role": "user", "content": user_text})
    memory[user_id] = memory[user_id][-10:]
    msgs = [{"role": "system", "content": SYSTEM}] + memory[user_id]
    r = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {GROQ_KEY}", "Content-Type": "application/json"},
        json={"model": "openai/gpt-oss-20b", "messages": msgs, "temperature": 0.7, "max_tokens": 500},
        timeout=30
    )
    reply = r.json()["choices"][0]["message"]["content"]
    memory[user_id].append({"role": "assistant", "content": reply})
    return reply

def send(chat_id, text):
    requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        json={"chat_id": chat_id, "text": text}, timeout=20)

def send_voice(chat_id, text):
    try:
        from gtts import gTTS
        tts = gTTS(text=text, lang='ar')
        tts.save("/tmp/voice.mp3")
        with open("/tmp/voice.mp3", "rb") as f:
            requests.post(f"https://api.telegram.org/bot{TOKEN}/sendVoice", data={"chat_id": chat_id}, files={"voice": f}, timeout=30)
    except Exception as e:
        print("خطأ فويس:", e, flush=True)
        send(chat_id, text)

print("بوت شعيطي شغال - سيرفر", flush=True)
offset = None
try:
    d = requests.get(f"https://api.telegram.org/bot{TOKEN}/getUpdates", params={"offset": -1}, timeout=10).json()
    if d.get("result"):
        offset = d["result"][-1]["update_id"] + 1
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
            chat_id = msg.get("chat", {}).get("id")
            user_id = msg.get("from", {}).get("id")
            if not chat_id:
                continue

            # فويس
            if "voice" in msg:
                try:
                    fid = msg["voice"]["file_id"]
                    f = requests.get(f"https://api.telegram.org/bot{TOKEN}/getFile?file_id={fid}").json()["result"]["file_path"]
                    url = f"https://api.telegram.org/file/bot{TOKEN}/{f}"
                    audio = requests.get(url).content
                    open("/tmp/in.ogg", "wb").write(audio)
                    with open("/tmp/in.ogg", "rb") as af:
                        r = requests.post("https://api.groq.com/openai/v1/audio/transcriptions",
                            headers={"Authorization": f"Bearer {GROQ_KEY}"},
                            files={"file": af}, data={"model": "whisper-large-v3"})
                        text = r.json().get("text", "")
                    reply = groq_reply(user_id, text)
                    send_voice(chat_id, reply)
                except Exception as e:
                    print("خطأ فويس:", e, flush=True)
                    send(chat_id, "ما سمعتك عدل، عيد الفويس")
                continue

            text = msg.get("text", "")
            if not text:
                continue

            # قروب: يرد بس اذا نادوه باسمه
            chat_type = msg.get("chat", {}).get("type", "")
            if chat_type in ["group", "supergroup"] and "شعيطي" not in text and "/start" not in text:
                continue

            if text == "/start":
                send(chat_id, "هلا فيك! انا شعيطي، شتبي؟\nجرب /نكتة /صورة /سؤال")
                continue
            if text.startswith("/نكتة"):
                jokes = ["شعيطي قالوا له ليش تدرس؟ قال عشان اصير شعيطي متعلم 😂", "واحد شعيطي دخل مطعم قال ابي اكل شعيطي، قالوا ما عندنا، قال اجل ليش فاتحين؟ 😂"]
                send(chat_id, random.choice(jokes))
                continue
            if text.startswith("/صورة"):
                prompt = text.replace("/صورة", "").strip() or "شعيطي مضحك"
                send(chat_id, f"تخيل معاي: {prompt} ... شعيطي قاعد يرسمها بمخيلتك الحين 😂")
                continue
            if text.startswith("/سؤال"):
                q = random.choice([("شنو عاصمة الكويت؟", "الكويت"), ("كم 2+2؟", "4")])
                quiz[user_id] = q[1]
                send(chat_id, f"سؤال شعيطي: {q[0]}")
                continue
            if user_id in quiz:
                if quiz[user_id].lower() in text.lower():
                    send(chat_id, "صح يا شعيطي! كفووو 🎉")
                else:
                    send(chat_id, f"غلط! الجواب الصح: {quiz[user_id]}")
                del quiz[user_id]
                continue

            try:
                reply = groq_reply(user_id, text)
            except Exception as e:
                print("خطأ Groq:", e, flush=True)
                reply = "صار خطأ، حاول مرة ثانية"
            send(chat_id, reply)
    except Exception as e:
        print("خطأ:", e, flush=True)
        time.sleep(3)
        
