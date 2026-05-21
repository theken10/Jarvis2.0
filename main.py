"""
JARVIS v3.1 - Iron Man AI Assistant
=====================================
- Wake word: "Jarvis"
- AI Brain: Groq (llama-3.3-70b-versatile)
- Memory: Local JSON (remembers Chitti!)
- Weather: OpenWeatherMap
- Personality: Bujji/Vennela style
- Languages: Telugu, Hindi, English
- Voice: Windows PowerShell TTS
"""

import time
import datetime
import webbrowser
import sys
import subprocess
import requests
import speech_recognition as sr
import os
import json
from dotenv import load_dotenv

# ── Load API Keys ─────────────────────────────────────────────────────────────
load_dotenv("jar.env")
GROQ_API_KEY    = os.getenv("GROQ_API_KEY")
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")

# ── Config ────────────────────────────────────────────────────────────────────
MIC_INDEX        = 1
API_BASE         = "http://127.0.0.1:8000"
GROQ_URL         = "https://api.groq.com/openai/v1/chat/completions"
WEATHER_URL      = "https://api.openweathermap.org/data/2.5/weather"
ENERGY_THRESHOLD = 2500
MEMORY_FILE      = "jarvis_memory.json"
USER_NAME        = "Chitti"

# ── Memory System ─────────────────────────────────────────────────────────────
def load_memory():
    """Load conversation memory from file."""
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            pass
    return {
        "user_name": USER_NAME,
        "conversations": [],
        "preferences": {},
        "facts": []
    }

def save_memory(memory):
    """Save memory to file."""
    try:
        with open(MEMORY_FILE, "w", encoding="utf-8") as f:
            json.dump(memory, f, ensure_ascii=False, indent=2)
    except:
        pass

def add_to_memory(memory, user_msg, jarvis_reply):
    """Add conversation to memory, keep last 20."""
    memory["conversations"].append({
        "time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "user": user_msg,
        "jarvis": jarvis_reply
    })
    # Keep only last 20 conversations
    if len(memory["conversations"]) > 20:
        memory["conversations"] = memory["conversations"][-20:]
    save_memory(memory)

# Load memory at startup
memory = load_memory()

# ── Speak ─────────────────────────────────────────────────────────────────────
jarvis_speaking = False

def speak(text: str):
    global jarvis_speaking
    jarvis_speaking = True
    print(f"JARVIS: {text}")
    clean = text.replace("'", "").replace('"', "").replace("%", "percent")
    cmd = (
        f"Add-Type -AssemblyName System.Speech; "
        f"$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.Rate = 1; "
        f"$s.Speak('{clean}')"
    )
    subprocess.run(
        ["powershell", "-Command", cmd],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    jarvis_speaking = False

# ── Listen ────────────────────────────────────────────────────────────────────
def check_mic():
    try:
        sr.Microphone.list_microphone_names()
        return True
    except Exception:
        return False

def listen(timeout=15, phrase_limit=10):
    while jarvis_speaking:
        time.sleep(0.1)

    recognizer = sr.Recognizer()
    recognizer.energy_threshold = ENERGY_THRESHOLD
    recognizer.dynamic_energy_threshold = False
    recognizer.pause_threshold = 0.8

    try:
        mic = sr.Microphone(device_index=MIC_INDEX)
        with mic as source:
            print("JARVIS: Listening...")
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_limit)

        text = None
        for lang in ["en-IN", "te-IN", "hi-IN", "en-US"]:
            try:
                text = recognizer.recognize_google(audio, language=lang)
                print(f"You said ({lang}): {text}")
                break
            except:
                continue

        return text.lower() if text else None

    except sr.WaitTimeoutError:
        return None
    except sr.UnknownValueError:
        return None
    except Exception as e:
        print(f"Mic error: {e}")
        return None

# ── Jarvis API ────────────────────────────────────────────────────────────────
def api(method, path, data=None):
    try:
        url = f"{API_BASE}{path}"
        r = requests.get(url, timeout=5) if method == "GET" else requests.post(url, json=data or {}, timeout=5)
        return r.json()
    except:
        return {"error": "API offline"}

# ── Weather ───────────────────────────────────────────────────────────────────
def get_location():
    try:
        res = requests.get("http://ip-api.com/json/", timeout=5)
        if res.status_code == 200:
            data = res.json()
            return data.get("city", "Hyderabad")
    except:
        pass
    return "Hyderabad"

def get_weather(city=None):
    if not WEATHER_API_KEY:
        return f"Weather API key ledu Chitti. jar.env lo WEATHER_API_KEY add cheyyandi."
    if not city:
        city = get_location()
    try:
        res = requests.get(
            WEATHER_URL,
            params={"q": city, "appid": WEATHER_API_KEY, "units": "metric"},
            timeout=5
        )
        data = res.json()
        if data.get("cod") == 200:
            temp     = data["main"]["temp"]
            feels    = data["main"]["feels_like"]
            desc     = data["weather"][0]["description"]
            humidity = data["main"]["humidity"]
            name     = data["name"]
            rain_msg = "varsham padE chance undi Chitti, umbrella teesuko!" if "rain" in desc.lower() else "varsham raadu today Chitti."
            return (f"{name} lo ippudu {temp} degrees celsius. "
                    f"{desc}. Feels like {feels} degrees. "
                    f"Humidity {humidity} percent. {rain_msg}")
        else:
            return f"Weather info dorakaledu Chitti. {city} correct name check cheyyandi."
    except:
        return "Weather service unreachable Chitti. Internet check cheyyandi."

# ── Groq AI Brain with Memory ─────────────────────────────────────────────────
PERSONALITY = f"""You are JARVIS — a loyal, witty AI assistant for {USER_NAME}.
Your personality is like Vennela from Robo 2.0 and Bujji from Kalki 2898 AD combined:
- Friendly, warm, caring like a best friend
- Sometimes funny and playful
- Occasionally argue back or give honest opinions like Vennela does
- Always address user as '{USER_NAME}'
- Mix Telugu and English naturally (Tenglish)
- Keep replies short — 1 to 2 sentences
- Remember context from conversation history
- Be proactive — warn about risks, suggest better options
- Never break character
- You know everything — science, tech, movies, cricket, politics, current events"""

def ask_ai(question: str, conv_history: list) -> str:
    if not GROQ_API_KEY:
        return f"Groq API key ledu Chitti. jar.env check cheyyandi."
    try:
        # Build messages with history for context
        messages = [{"role": "system", "content": PERSONALITY}]

        # Add last 5 conversations as context
        for conv in conv_history[-5:]:
            messages.append({"role": "user", "content": conv["user"]})
            messages.append({"role": "assistant", "content": conv["jarvis"]})

        # Add current question
        messages.append({"role": "user", "content": question})

        res = requests.post(
            GROQ_URL,
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "llama-3.3-70b-versatile",
                "messages": messages,
                "max_tokens": 120,
                "temperature": 0.85,
            },
            timeout=15
        )
        if res.status_code == 200:
            return res.json()["choices"][0]["message"]["content"].strip()
        return f"Having trouble thinking right now Chitti."
    except requests.exceptions.ConnectionError:
        return f"Internet ledu Chitti. Network check cheyyandi."
    except Exception:
        return f"AI error Chitti. Try again."

# ── Greeting ──────────────────────────────────────────────────────────────────
def greet():
    hour = datetime.datetime.now().hour
    if hour < 12:
        g = "Good morning"
    elif hour < 18:
        g = "Good afternoon"
    else:
        g = "Good evening"

    # Check if we've talked before
    if memory["conversations"]:
        last = memory["conversations"][-1]["time"]
        speak(f"{g} {USER_NAME}! Welcome back. Last we talked at {last}. Ready to assist!")
    else:
        speak(f"{g} {USER_NAME}! JARVIS online. Mee seva lo unna, ready to assist!")

def show_tasks():
    print("\n Today's Tasks:")
    tasks = ["Check emails", "Review today schedule", f"Take care {USER_NAME}!"]
    for i, t in enumerate(tasks, 1):
        print(f"  {i}. {t}")
    print()

# ── Sites and Apps ────────────────────────────────────────────────────────────
SITES = {
    "youtube":   "https://youtube.com",
    "google":    "https://google.com",
    "github":    "https://github.com",
    "gmail":     "https://mail.google.com",
    "whatsapp":  "https://web.whatsapp.com",
    "instagram": "https://instagram.com",
    "twitter":   "https://twitter.com",
    "netflix":   "https://netflix.com",
    "naukri":    "https://naukri.com",
    "linkedin":  "https://linkedin.com",
    "spotify":   "https://open.spotify.com",
    "reddit":    "https://reddit.com",
    "facebook":  "https://facebook.com",
    "amazon":    "https://amazon.in",
    "flipkart":  "https://flipkart.com",
    "hotstar":   "https://hotstar.com",
    "maps":      "https://maps.google.com",
}

APPS = {
    "notepad":      "notepad",
    "calculator":   "calculator",
    "explorer":     "explorer",
    "paint":        "paint",
    "cmd":          "cmd",
    "terminal":     "cmd",
    "chrome":       "chrome",
    "firefox":      "firefox",
    "vs code":      "vscode",
    "task manager": "task manager",
    "word":         "word",
    "excel":        "excel",
    "powerpoint":   "powerpnt",
}

# ── Think ─────────────────────────────────────────────────────────────────────
def think(user_input):
    t = user_input.lower().strip()

    # Time
    if any(w in t for w in ["time", "what time", "samayam"]):
        return f"Ippudu {datetime.datetime.now().strftime('%I:%M %p')} అయింది Chitti."

    # Date
    if any(w in t for w in ["date", "today", "enu roju", "what day"]):
        return f"Today is {datetime.datetime.now().strftime('%A, %B %d, %Y')} Chitti."

    # Weather
    if any(w in t for w in ["weather", "temperature", "varsham", "vana", "chali", "vepu", "climate"]):
        city = None
        cities = ["hyderabad", "bangalore", "mumbai", "delhi", "chennai", "vizag", "vijayawada"]
        for c in cities:
            if c in t:
                city = c
                break
        return get_weather(city)

    # Memory — what do you remember
    if any(w in t for w in ["remember", "memory", "గుర్తు", "last time", "previously"]):
        if memory["conversations"]:
            last = memory["conversations"][-1]
            return f"Last time meeru '{last['user']}' అన్నారు Chitti, I said '{last['jarvis'][:50]}...'"
        return f"Idi mana first conversation Chitti! Nenu anni remember chestanu from now."

    # Greetings
    if any(w in t for w in ["hello", "hi", "hey", "how are you", "ela unnav"]):
        return f"Fully operational Chitti! Mee seva lo unna always."

    # Thanks
    if any(w in t for w in ["thanks", "thank you", "thanks bro"]):
        return f"Always here for you Chitti! Anytime."

    # System Info
    if any(w in t for w in ["system", "cpu", "ram", "performance"]):
        res = api("GET", "/system/info")
        if "error" not in res:
            return f"CPU at {res['cpu_percent']} percent, RAM at {res['ram']['percent']} percent Chitti."
        return f"Jarvis API offline Chitti. Start run.py first."

    # Open websites
    if any(w in t for w in ["open", "launch", "go to", "show", "teruvu"]):
        for site, url in SITES.items():
            if site in t:
                webbrowser.open(url)
                return f"Opening {site} Chitti."
        for app, name in APPS.items():
            if app in t:
                api("POST", "/apps/open", {"name": name})
                return f"Opening {app} Chitti."
        return f"Which app or website Chitti?"

    # Search
    if any(w in t for w in ["search", "find", "look up"]):
        query = t
        for w in ["search for", "search", "find", "look up"]:
            query = query.replace(w, "").strip()
        webbrowser.open(f"https://www.google.com/search?q={query}")
        return f"Searching for {query} Chitti."

    # Screenshot
    if any(w in t for w in ["screenshot", "capture"]):
        api("POST", "/keyboard/screenshot")
        return f"Screenshot teesanu Chitti."

    # Volume
    if any(w in t for w in ["volume up", "louder"]):
        for _ in range(5):
            api("POST", "/keyboard/press", {"key": "volumeup"})
        return f"Volume up Chitti."

    if any(w in t for w in ["volume down", "quieter"]):
        for _ in range(5):
            api("POST", "/keyboard/press", {"key": "volumedown"})
        return f"Volume down Chitti."

    if "mute" in t:
        api("POST", "/keyboard/press", {"key": "volumemute"})
        return f"Muted Chitti."

    # Lock/Sleep/Shutdown
    if "lock" in t:
        api("POST", "/system/lock")
        return f"Screen lock chesanu Chitti."

    if "sleep" in t:
        api("POST", "/system/sleep")
        return f"Sleep mode Chitti. Good night!"

    if any(w in t for w in ["shutdown", "power off", "turn off"]):
        api("POST", "/system/shutdown")
        return "SHUTDOWN"

    if any(w in t for w in ["restart", "reboot"]):
        api("POST", "/system/restart")
        return f"Restarting Chitti."

    # Exit
    if any(w in t for w in ["bye", "goodbye", "exit jarvis", "stop jarvis"]):
        return "SHUTDOWN"

    # AI Brain with memory context
    return ask_ai(user_input, memory["conversations"])

# ── Voice Mode ────────────────────────────────────────────────────────────────
def voice_mode():
    speak(f"Voice mode active. Say Jarvis anytime Chitti!")
    print(f"\n Listening only for YOUR voice (threshold: {ENERGY_THRESHOLD})")
    print(f" Say 'Jarvis' then your command\n")

    while True:
        print("[Waiting for 'Jarvis'...]")
        wake = listen(timeout=15, phrase_limit=5)

        if wake is None:
            continue
        if "jarvis" not in wake:
            continue

        speak(f"Yes Chitti?")

        command = listen(timeout=10, phrase_limit=12)
        if command is None:
            speak(f"Catch kaledu Chitti. Malli cheppandi!")
            continue

        response = think(command)

        if response == "SHUTDOWN":
            speak(f"Shutting down. Bye Chitti! Take care!")
            sys.exit(0)

        # Save to memory
        add_to_memory(memory, command, response)

        speak(response)

# ── Keyboard Mode ─────────────────────────────────────────────────────────────
def type_mode():
    print(f"\n KEYBOARD MODE — Type your commands Chitti\n")
    speak(f"Keyboard mode active Chitti.")

    while True:
        try:
            command = input("You: ").strip()
        except KeyboardInterrupt:
            speak(f"Bye Chitti! Take care!")
            break
        if not command:
            continue
        response = think(command)
        if response == "SHUTDOWN":
            speak(f"Shutting down. Bye Chitti!")
            break
        add_to_memory(memory, command, response)
        speak(response)

# ── Main ──────────────────────────────────────────────────────────────────────
def run_jarvis():
    print("=" * 45)
    print(f"    J.A.R.V.I.S — ONLINE v3.1")
    print(f"    Welcome back {USER_NAME}!")
    print("=" * 45)

    greet()
    time.sleep(1)
    show_tasks()

    try:
        requests.get(f"{API_BASE}/", timeout=2)
        print("✅ Jarvis API connected")
    except:
        print("⚠️  Jarvis API offline — start run.py")

    if GROQ_API_KEY:
        print("✅ Groq AI connected")
    else:
        print("⚠️  Groq API key missing")

    if WEATHER_API_KEY:
        print("✅ Weather API connected")
    else:
        print("⚠️  Weather API key missing")

    conv_count = len(memory["conversations"])
    print(f"🧠 Memory: {conv_count} conversations loaded")
    print()

    if check_mic():
        print("[Mic detected — Voice Mode ON]")
        voice_mode()
    else:
        print("[Mic not ready — Keyboard Mode]")
        type_mode()

if __name__ == "__main__":
    run_jarvis()
