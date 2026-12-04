import re
from urllib.parse import quote_plus


def think(user_input):
    """
    JARVIS brain - user input ki smart reply isthundi.
    Free mode: rule-based smart replies (API key అక్కర్లేదు).
    Later: Claude/GPT API connect cheyyadam.
    """
    user_input = user_input.lower().strip()
    words = set(re.findall(r"\b[\w']+\b", user_input))

    # --- Time / Date ---
    if "time" in words or "time enti" in user_input:
        import datetime
        now = datetime.datetime.now().strftime("%I:%M %p")
        return f"Current time is {now} boss."

    if words.intersection({"date", "today"}) or "entha tariku" in user_input:
        import datetime
        today = datetime.datetime.now().strftime("%A, %B %d, %Y")
        return f"Today is {today}."

    # --- Greetings ---
    if words.intersection({"hello", "hi", "hey", "jarvis"}):
        return "Hello boss! How can I help you today?"

    if "how are you" in user_input or "ela unnav" in user_input:
        return "I am fully operational boss. Ready to assist you!"

    # --- Open Apps ---
    app_urls = {
        "youtube": "https://youtube.com",
        "google": "https://google.com",
        "github": "https://github.com",
        "naukri": "https://naukri.com",
    }
    for app, url in app_urls.items():
        if f"open {app}" in user_input:
            import webbrowser
            webbrowser.open(url)
            suffix = " for job search" if app == "naukri" else ""
            return f"Opening {app.title()}{suffix} boss."

    # --- Search ---
    if user_input.startswith("search "):
        query = user_input[len("search "):].strip()
        if not query:
            return "Tell me what you want me to search for, boss."
        import webbrowser
        webbrowser.open(f"https://www.google.com/search?q={quote_plus(query)}")
        return f"Searching for {query} boss."

    # --- System ---
    if words.intersection({"shutdown", "stop", "bye", "exit"}):
        return "SHUTDOWN"

    if words.intersection({"thank", "thanks"}):
        return "Always here for you boss!"

    # --- Default ---
    return f"I heard you say: {user_input}. I am still learning boss. More features coming soon!"
