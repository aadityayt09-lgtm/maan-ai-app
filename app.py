import os
import json
import html
from datetime import datetime, timedelta
from typing import List, Dict

import streamlit as st

try:
    from openai import OpenAI
except Exception:
    OpenAI = None

try:
    from duckduckgo_search import DDGS
except Exception:
    DDGS = None


# =========================
# PAGE CONFIG
# =========================
st.set_page_config(
    page_title="MAAN AI",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =========================
# APP CONFIG
# =========================
APP_NAME = "MAAN AI"
OWNER_NAME = "Aaditya Mahajan"
OWNER_AGE = "19"
OWNER_LOCATION = "Barwani, Madhya Pradesh, India"
CREATED_YEAR = "2026"

def get_secret(name: str, default: str = "") -> str:
    try:
        return st.secrets.get(name, default)
    except Exception:
        return os.getenv(name, default)

OPENROUTER_API_KEY = get_secret("OPENROUTER_API_KEY", "")
OPENROUTER_MODEL = get_secret("OPENROUTER_MODEL", "openai/gpt-4o-mini")
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

DATA_DIR = "data"
USERS_FILE = os.path.join(DATA_DIR, "users.json")
CHATS_FILE = os.path.join(DATA_DIR, "chats.json")
LOGS_FILE = os.path.join(DATA_DIR, "logs.json")

ADMIN_USERS = {
    "aadityamahajan815@gmail.com",
}
ADMIN_SECRET = "maanadmin123"

MAX_MESSAGES_PER_MINUTE = 6

CHARACTER_STYLES = {
    "Normal": "Speak like a smart, natural, premium AI assistant.",
    "Mother": "Speak warmly, lovingly, gently, and supportively like a caring mother.",
    "Father": "Speak clearly, wisely, maturely, and protectively like a caring father.",
    "Brother": "Speak casually, supportively, and naturally like a good brother.",
    "Sister": "Speak sweetly, warmly, and naturally like a caring sister.",
}


# =========================
# FILE HELPERS
# =========================
def ensure_data_files() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)

    defaults = [
        (USERS_FILE, {}),
        (CHATS_FILE, {}),
        (LOGS_FILE, []),
    ]

    for path, default in defaults:
        if not os.path.exists(path):
            with open(path, "w", encoding="utf-8") as f:
                json.dump(default, f, ensure_ascii=False, indent=2)


def load_json(path: str, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path: str, data) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


ensure_data_files()


# =========================
# SESSION STATE
# =========================
def init_state() -> None:
    defaults = {
        "logged_in": False,
        "username": "",
        "messages": [],
        "character_mode": "Normal",
        "internet_research": True,
        "chat_title": "New Chat",
        "saved_chats": [],
        "message_timestamps": [],
        "admin_unlocked": False,
        "current_chat_loaded": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


init_state()


# =========================
# CSS
# =========================
st.markdown(
    """
    <style>
    :root {
        --bg-main: #060816;
        --bg-sidebar: #121827;
        --bg-sidebar-2: #0e1422;
        --text-main: #ffffff;
        --text-soft: #9ea8bd;
        --border: rgba(255,255,255,0.08);
        --user-grad-1: #202938;
        --user-grad-2: #131a28;
        --bot-grad-1: #121a2b;
        --bot-grad-2: #1a2a4b;
    }

    html, body, [class*="css"] {
        font-family: Inter, system-ui, sans-serif;
    }

    .stApp {
        background: radial-gradient(circle at top left, #0a1224 0%, #060816 55%, #04050b 100%);
        color: var(--text-main);
    }

    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, var(--bg-sidebar) 0%, var(--bg-sidebar-2) 100%);
        border-right: 1px solid var(--border);
        min-width: 290px !important;
        max-width: 290px !important;
    }

    .block-container {
        max-width: 1200px;
        padding-top: 1.45rem;
        padding-bottom: 8rem;
    }

    .brand-title {
        font-size: 44px;
        font-weight: 900;
        letter-spacing: -1px;
        margin: 0;
        color: #ffffff;
        line-height: 1.15;
        padding-top: 4px;
        text-align: center;
    }

    .msg-wrap {
        display: flex;
        width: 100%;
        margin: 18px 0;
    }

    .msg-user {
        justify-content: flex-end;
    }

    .msg-ai {
        justify-content: flex-start;
    }

    .bubble {
        max-width: 78%;
        padding: 15px 17px;
        border-radius: 22px;
        line-height: 1.7;
        font-size: 15.5px;
        border: 1px solid rgba(255,255,255,0.07);
        box-shadow: 0 10px 28px rgba(0,0,0,0.22);
        white-space: pre-wrap;
        word-wrap: break-word;
    }

    .bubble.user {
        background: linear-gradient(135deg, var(--user-grad-1), var(--user-grad-2));
        color: #ffffff;
        border-bottom-right-radius: 8px;
    }

    .bubble.ai {
        background: linear-gradient(135deg, var(--bot-grad-1), var(--bot-grad-2));
        color: #ffffff;
        border-bottom-left-radius: 8px;
    }

    .empty-card {
        max-width: 760px;
        margin: 90px auto 0 auto;
        text-align: center;
        background: linear-gradient(180deg, rgba(255,255,255,0.03), rgba(255,255,255,0.02));
        border: 1px solid rgba(255,255,255,0.06);
        border-radius: 24px;
        padding: 28px 24px;
        box-shadow: 0 20px 40px rgba(0,0,0,0.18);
    }

    .empty-title {
        font-size: 28px;
        font-weight: 800;
        margin-bottom: 8px;
        color: #ffffff;
    }

    .empty-sub {
        color: var(--text-soft);
        font-size: 14px;
    }

    .sidebar-head {
        font-size: 28px;
        font-weight: 900;
        color: #ffffff;
        margin-top: 4px;
        margin-bottom: 10px;
        letter-spacing: -0.5px;
    }

    .sidebar-user {
        color: #cfd7ea;
        font-size: 13px;
        margin-bottom: 18px;
        line-height: 1.5;
        word-break: break-word;
    }

    .section-label {
        color: #dfe6f6;
        font-size: 13px;
        font-weight: 700;
        margin-top: 16px;
        margin-bottom: 8px;
        letter-spacing: 0.2px;
    }

    .footer-space {
        height: 100px;
    }

    div[data-testid="stChatInput"] {
        position: fixed;
        bottom: 16px;
        left: 318px;
        right: 24px;
        z-index: 999;
    }

    div[data-testid="stButton"] button {
        border-radius: 14px !important;
        height: 46px;
        border: 1px solid rgba(255,255,255,0.08) !important;
        background: rgba(255,255,255,0.035) !important;
        color: white !important;
        font-weight: 600 !important;
        box-shadow: none !important;
    }

    div[data-testid="stTextInput"] input,
    div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
        border-radius: 14px !important;
    }

    .stExpander {
        border-radius: 18px !important;
        border: 1px solid rgba(255,255,255,0.07) !important;
        background: rgba(255,255,255,0.025) !important;
    }

    @media (max-width: 1100px) {
        div[data-testid="stChatInput"] {
            left: 18px;
            right: 18px;
        }
        .bubble {
            max-width: 100%;
        }
        .brand-title {
            font-size: 34px;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# =========================
# DATA HELPERS
# =========================
def load_users() -> Dict[str, str]:
    return load_json(USERS_FILE, {})


def save_users(users: Dict[str, str]) -> None:
    save_json(USERS_FILE, users)


def load_all_chats() -> Dict[str, List[Dict]]:
    return load_json(CHATS_FILE, {})


def save_all_chats(all_chats: Dict[str, List[Dict]]) -> None:
    save_json(CHATS_FILE, all_chats)


def load_user_chats(username: str) -> List[Dict]:
    all_chats = load_all_chats()
    return all_chats.get(username, [])


def save_user_chats(username: str, chats: List[Dict]) -> None:
    all_chats = load_all_chats()
    all_chats[username] = chats
    save_all_chats(all_chats)


def sync_session_chats_from_file() -> None:
    if st.session_state.username:
        st.session_state.saved_chats = load_user_chats(st.session_state.username)


def load_last_chat_into_session() -> None:
    if not st.session_state.username:
        return

    st.session_state.saved_chats = load_user_chats(st.session_state.username)

    if st.session_state.messages:
        return

    if st.session_state.saved_chats:
        latest_chat = st.session_state.saved_chats[0]
        st.session_state.chat_title = latest_chat.get("title", "New Chat")
        st.session_state.messages = latest_chat.get("messages", [])
    else:
        st.session_state.chat_title = "New Chat"
        st.session_state.messages = []


def load_logs() -> List[Dict]:
    return load_json(LOGS_FILE, [])


def save_logs(logs: List[Dict]) -> None:
    save_json(LOGS_FILE, logs)


def add_log(event_type: str, detail: Dict) -> None:
    logs = load_logs()
    logs.append(
        {
            "time": datetime.now().isoformat(),
            "user": st.session_state.get("username", ""),
            "event": event_type,
            "detail": detail,
        }
    )
    logs = logs[-1000:]
    save_logs(logs)


# =========================
# HELPERS
# =========================
def is_admin_user() -> bool:
    return st.session_state.username.strip().lower() in ADMIN_USERS


def escape_html(text: str) -> str:
    return html.escape(text)


def get_memory_context() -> str:
    relevant_memory = []
    for msg in st.session_state.messages[-20:]:
        role = "User" if msg["role"] == "user" else "Assistant"
        relevant_memory.append(f"{role}: {msg['content']}")
    return "\n".join(relevant_memory)


def contains_any(text: str, words: List[str]) -> bool:
    return any(w in text for w in words)


def should_use_research(user_prompt: str) -> bool:
    text = user_prompt.lower().strip()

    no_research_phrases = [
        "tera naam", "tumhara naam", "mera naam", "tu kon", "tum kaun ho",
        "who are you", "kisne banaya", "tko kisne banaya", "tere bare me",
        "apne bare me bata", "hi", "hello", "hey", "or suna", "aur suna",
        "i am sad", "me sad hu", "main sad hu"
    ]
    if contains_any(text, no_research_phrases):
        return False

    research_keywords = [
        "who is", "kon hai", "kaun hai", "kya hai", "what is",
        "kitne", "how many", "prime minister", "president", "ceo",
        "capital", "latest", "news", "history", "age", "net worth",
        "amitabh", "carry minati", "carryminati", "india", "state",
        "about", "biography", "full form", "meaning", "date", "where", "when",
        "population", "current", "today", "price", "law", "government"
    ]
    return contains_any(text, research_keywords)


def is_rate_limited() -> bool:
    now = datetime.now()
    valid_times = []
    for ts in st.session_state.message_timestamps:
        try:
            dt = datetime.fromisoformat(ts)
            if now - dt <= timedelta(minutes=1):
                valid_times.append(ts)
        except Exception:
            pass
    st.session_state.message_timestamps = valid_times
    return len(valid_times) >= MAX_MESSAGES_PER_MINUTE


def add_message_timestamp() -> None:
    st.session_state.message_timestamps.append(datetime.now().isoformat())


def get_system_prompt() -> str:
    character_text = CHARACTER_STYLES.get(
        st.session_state.character_mode,
        CHARACTER_STYLES["Normal"]
    )
    memory_context = get_memory_context()

    return f"""
You are {APP_NAME}, a smart, natural, premium AI assistant.

Identity facts:
- Your name is {APP_NAME}
- You were created in {CREATED_YEAR}
- You were created by {OWNER_NAME}
- Owner age: {OWNER_AGE}
- Owner location: {OWNER_LOCATION}

Rules:
- Always remember that you were created by {OWNER_NAME} in {CREATED_YEAR}.
- If someone asks who created you, say clearly that {OWNER_NAME} created you in {CREATED_YEAR}.
- If someone asks when you were made, say you were created in {CREATED_YEAR}.
- Never say you were created in 2023.
- Never say you do not know who created you.
- Keep replies natural, smooth, emotional, smart, and human-like.
- Stay on topic and do not get distracted.
- Remember the conversation context strongly.
- Use previous chat context carefully.
- Only reveal owner details if the user clearly asks.
- Never reveal owner details randomly.
- If asked your own name, answer that your name is {APP_NAME}.
- Internet research is available internally when needed for factual help.
- If the user speaks in Hinglish, reply naturally in Hinglish.
- Do not sound robotic.
- Give useful, direct, polished answers.

Character behavior:
- {character_text}

Recent memory:
{memory_context}
""".strip()


def run_web_research(query: str) -> List[Dict]:
    if not st.session_state.internet_research or DDGS is None:
        return []
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=4))
            add_log("research_used", {"query": query, "results_count": len(results)})
            return results
    except Exception:
        return []


def format_research(results: List[Dict]) -> str:
    if not results:
        return ""
    lines = []
    for i, item in enumerate(results[:4], start=1):
        title = item.get("title", "No title")
        body = item.get("body", "")
        lines.append(f"{i}. {title}\n{body}")
    return "\n\n".join(lines)


def generate_emotional_fallback(text: str) -> str:
    if contains_any(text, ["sad", "depressed", "alone", "cry", "hurt", "broken", "me bhot sad hu", "main sad hu", "dukhi"]):
        mode = st.session_state.character_mode
        if mode == "Mother":
            return "Beta, mujhe bura lag raha hai ki tum itna heavy feel kar rahe ho. Main yahin hoon, tum araam se mujhe batao kya hua."
        if mode == "Father":
            return "Dekho, mushkil waqt sabke life me aata hai. Tum akela mat feel karo, calmly batao kya hua, main tumhare saath hoon."
        if mode == "Brother":
            return "Bhai, tension mat le, main yahin hoon. Jo bhi hua hai seedha bata, milke handle karte hain."
        if mode == "Sister":
            return "Sun na, itna andar mat rakho. Main yahin hoon, jo feel kar rahe ho mujhe batao."
        return "Mujhe bura lag raha hai ki tum sad feel kar rahe ho. Main yahin hoon, agar chaho to jo hua hai mujhe bata sakte ho."
    return ""


def generate_fallback_reply(user_text: str, research_context: str = "") -> str:
    text = user_text.lower().strip()

    emotional = generate_emotional_fallback(text)
    if emotional:
        return emotional

    if "tera naam" in text or "tumhara naam" in text or "your name" in text or "naam kya hai" in text:
        return f"Mera naam {APP_NAME} hai."

    if "tu kon" in text or "tum kaun ho" in text or "who are you" in text:
        return f"Main {APP_NAME} hoon, mujhe {OWNER_NAME} ne {CREATED_YEAR} me banaya hai."

    if "kisne banaya" in text or "tko kisne banaya" in text or "who made you" in text:
        return f"Mujhe {OWNER_NAME} ne {CREATED_YEAR} me banaya hai."

    if "kab bana" in text or "when were you made" in text or "when were you created" in text:
        return f"Mujhe {CREATED_YEAR} me banaya gaya tha."

    if research_context:
        return (
            f"Maine is topic par useful info dekhi hai:\n\n{research_context}\n\n"
            "Agar chaho to main ise aur simple me bhi samjha sakta hoon."
        )

    if st.session_state.character_mode == "Mother":
        return "Beta, jo poochna hai clearly bolo, main pyaar se help karti hoon."
    if st.session_state.character_mode == "Father":
        return "Jo poochna hai seedha bolo, main proper jawab dunga."
    if st.session_state.character_mode == "Brother":
        return "Bhai, seedha bol kya chahiye, main help karta hoon."
    if st.session_state.character_mode == "Sister":
        return "Sun na, clearly bolo kya chahiye, main help karti hoon."

    return "Jo poochna hai clearly bolo, main proper jawab dunga."


def build_openrouter_messages(user_prompt: str, research_context: str = "") -> List[Dict[str, str]]:
    msgs = [{"role": "system", "content": get_system_prompt()}]

    for m in st.session_state.messages[-15:]:
        role = "assistant" if m["role"] == "assistant" else "user"
        msgs.append({"role": role, "content": m["content"]})

    final_user = user_prompt
    if research_context:
        final_user += f"\n\nHelpful factual context:\n{research_context}"

    msgs.append({"role": "user", "content": final_user})
    return msgs


def call_openrouter(user_prompt: str, research_context: str = "") -> str:
    if not OPENROUTER_API_KEY or OpenAI is None:
        return ""

    try:
        client = OpenAI(
            base_url=OPENROUTER_BASE_URL,
            api_key=OPENROUTER_API_KEY,
        )

        messages = build_openrouter_messages(user_prompt, research_context)

        response = client.chat.completions.create(
            model=OPENROUTER_MODEL,
            messages=messages,
            temperature=0.7,
        )

        text = response.choices[0].message.content.strip()
        if text:
            return text
        return ""
    except Exception as e:
        print("OPENROUTER ERROR:", e)
        return ""


def get_ai_reply(user_prompt: str, research_context: str = "") -> str:
    openrouter_reply = call_openrouter(user_prompt, research_context)
    if openrouter_reply:
        return openrouter_reply

    return generate_fallback_reply(user_prompt, research_context)


def save_current_chat_snapshot() -> None:
    title = st.session_state.chat_title.strip() or "New Chat"
    snapshot = {
        "title": title,
        "messages": list(st.session_state.messages),
        "updated_at": datetime.now().isoformat(),
    }

    replaced = False
    for i, item in enumerate(st.session_state.saved_chats):
        if item["title"] == title:
            st.session_state.saved_chats[i] = snapshot
            replaced = True
            break

    if not replaced and st.session_state.messages:
        st.session_state.saved_chats.insert(0, snapshot)

    if st.session_state.username:
        save_user_chats(st.session_state.username, st.session_state.saved_chats)


def start_new_chat() -> None:
    if st.session_state.messages:
        save_current_chat_snapshot()
    st.session_state.messages = []
    st.session_state.chat_title = "New Chat"
    add_log("new_chat", {"title": "New Chat"})


def load_chat(idx: int) -> None:
    selected = st.session_state.saved_chats[idx]
    st.session_state.chat_title = selected["title"]
    st.session_state.messages = list(selected["messages"])


def render_message(role: str, content: str) -> None:
    cls_wrap = "msg-user" if role == "user" else "msg-ai"
    cls_bubble = "user" if role == "user" else "ai"
    safe = escape_html(content)
    st.markdown(
        f'<div class="msg-wrap {cls_wrap}"><div class="bubble {cls_bubble}">{safe}</div></div>',
        unsafe_allow_html=True,
    )


# =========================
# LOGIN
# =========================
if not st.session_state.logged_in:
    c1, c2, c3 = st.columns([1.2, 2.2, 1.2])
    with c2:
        st.markdown("<div style='height:32px'></div>", unsafe_allow_html=True)
        st.markdown(
            """
            <div style="
                background: rgba(255,255,255,0.04);
                border: 1px solid rgba(255,255,255,0.08);
                border-radius: 24px;
                padding: 28px;
                box-shadow: 0 16px 36px rgba(0,0,0,0.22);
            ">
            """,
            unsafe_allow_html=True,
        )
        st.markdown(f"<div class='brand-title'>{APP_NAME}</div>", unsafe_allow_html=True)
        st.markdown(
            "<div style='color:#9ea8bd; margin-top:8px; margin-bottom:14px;'>Login ya Signup karke app open karo</div>",
            unsafe_allow_html=True,
        )

        mode = st.radio("Choose", ["Login", "Signup"], horizontal=True)
        username = st.text_input("Username or Email")
        password = st.text_input("Password", type="password")

        users_db = load_users()

        a, b = st.columns(2)
        with a:
            if st.button(mode, use_container_width=True):
                username = username.strip().lower()

                if not username or not password:
                    st.error("Username aur password dono bharo.")
                elif mode == "Signup":
                    if username in users_db:
                        st.error("Ye user already exist karta hai.")
                    else:
                        users_db[username] = password
                        save_users(users_db)
                        st.session_state.username = username
                        st.session_state.logged_in = True
                        sync_session_chats_from_file()
                        load_last_chat_into_session()
                        st.session_state.current_chat_loaded = True
                        add_log("signup", {"username": username})
                        st.rerun()
                else:
                    if users_db.get(username) == password:
                        st.session_state.username = username
                        st.session_state.logged_in = True
                        sync_session_chats_from_file()
                        load_last_chat_into_session()
                        st.session_state.current_chat_loaded = True
                        add_log("login", {"username": username})
                        st.rerun()
                    else:
                        st.error("Invalid username ya password.")
        with b:
            if st.button("Guest Enter", use_container_width=True):
                st.session_state.username = "guest"
                st.session_state.logged_in = True
                sync_session_chats_from_file()
                load_last_chat_into_session()
                st.session_state.current_chat_loaded = True
                add_log("guest_login", {"username": "guest"})
                st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)
    st.stop()


# =========================
# ACTIVE CHAT RESTORE
# =========================
if st.session_state.logged_in and not st.session_state.current_chat_loaded:
    load_last_chat_into_session()
    st.session_state.current_chat_loaded = True


# =========================
# SIDEBAR
# =========================
with st.sidebar:
    st.markdown(f"<div class='sidebar-head'>{APP_NAME}</div>", unsafe_allow_html=True)
    st.markdown(
        f"<div class='sidebar-user'>Logged in as:<br><strong>{escape_html(st.session_state.username)}</strong></div>",
        unsafe_allow_html=True,
    )

    if st.button("+ New Chat", use_container_width=True):
        start_new_chat()
        st.rerun()

    st.markdown("<div class='section-label'>Chats</div>", unsafe_allow_html=True)

    chat_titles = ["New Chat"] + [chat["title"] for chat in st.session_state.saved_chats]
    current_index = 0
    if st.session_state.chat_title in chat_titles:
        current_index = chat_titles.index(st.session_state.chat_title)

    selected_chat = st.selectbox(
        "Chats",
        options=chat_titles,
        index=current_index,
        label_visibility="collapsed",
    )

    if selected_chat == "New Chat":
        if st.session_state.chat_title != "New Chat":
            st.session_state.messages = []
            st.session_state.chat_title = "New Chat"
            st.rerun()
    else:
        for i, chat in enumerate(st.session_state.saved_chats):
            if chat["title"] == selected_chat and selected_chat != st.session_state.chat_title:
                load_chat(i)
                st.rerun()
                break

    with st.expander("Settings", expanded=False):
        st.session_state.character_mode = st.radio(
            "Character Mode",
            options=list(CHARACTER_STYLES.keys()),
            index=list(CHARACTER_STYLES.keys()).index(st.session_state.character_mode),
        )

        st.caption("Image generation: Coming Soon")

        if is_admin_user():
            secret = st.text_input("Admin Secret", type="password")
            if st.button("Unlock Admin", use_container_width=True):
                if secret == ADMIN_SECRET:
                    st.session_state.admin_unlocked = True
                else:
                    st.session_state.admin_unlocked = False
                    st.error("Wrong admin secret")

        if st.button("Logout", use_container_width=True):
            save_current_chat_snapshot()
            add_log("logout", {"username": st.session_state.username})
            st.session_state.logged_in = False
            st.session_state.username = ""
            st.session_state.messages = []
            st.session_state.chat_title = "New Chat"
            st.session_state.saved_chats = []
            st.session_state.message_timestamps = []
            st.session_state.admin_unlocked = False
            st.session_state.current_chat_loaded = False
            st.rerun()

    if is_admin_user() and st.session_state.admin_unlocked:
        with st.expander("Admin Panel", expanded=True):
            users = load_users()
            all_chats = load_all_chats()
            logs = load_logs()

            total_users = len(users)
            total_chat_threads = sum(len(v) for v in all_chats.values())
            total_messages = 0
            for user_chats in all_chats.values():
                for ch in user_chats:
                    total_messages += len(ch.get("messages", []))

            st.write(f"Users: {total_users}")
            st.write(f"Chat Threads: {total_chat_threads}")
            st.write(f"Messages: {total_messages}")
            st.write(f"Logs: {len(logs)}")

            st.markdown("**Users List**")
            user_keys = list(users.keys())
            if user_keys:
                for u in user_keys:
                    st.write(f"- {u}")
            else:
                st.caption("No users")

            st.markdown("**Recent Logs**")
            recent_logs = list(reversed(logs[-15:]))
            if recent_logs:
                for item in recent_logs:
                    detail_preview = ""
                    if isinstance(item.get("detail"), dict):
                        detail_preview = str(item["detail"])[:80]
                    st.write(f"{item['time']} | {item['user']} | {item['event']} | {detail_preview}")
            else:
                st.caption("No logs yet")

            st.markdown("---")
            st.markdown("**User Chat Viewer**")

            if user_keys:
                selected_user = st.selectbox("Select User", user_keys, key="admin_user_select")
                user_chats = all_chats.get(selected_user, [])

                if user_chats:
                    chat_titles_admin = [chat.get("title", "Untitled Chat") for chat in user_chats]
                    selected_chat_title = st.selectbox("Select Chat", chat_titles_admin, key="admin_chat_select")

                    selected_chat_obj = None
                    for ch in user_chats:
                        if ch.get("title", "Untitled Chat") == selected_chat_title:
                            selected_chat_obj = ch
                            break

                    if selected_chat_obj:
                        st.markdown(f"**Chat Title:** {selected_chat_obj.get('title', 'Untitled Chat')}")
                        st.markdown(f"**Updated At:** {selected_chat_obj.get('updated_at', '')}")

                        messages = selected_chat_obj.get("messages", [])
                        if messages:
                            for m in messages:
                                role = m.get("role", "")
                                content = m.get("content", "")
                                if role == "user":
                                    st.markdown(f"**User:** {content}")
                                else:
                                    st.markdown(f"**AI:** {content}")
                                st.markdown("---")
                        else:
                            st.caption("No messages in this chat.")
                else:
                    st.caption("Selected user has no saved chats.")


# =========================
# MAIN HEADER
# =========================
st.markdown(
    f"""
    <div style="margin-bottom: 10px; padding-top: 6px;">
        <div class="brand-title">{APP_NAME}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

if not st.session_state.messages:
    st.markdown(
        """
        <div class="empty-card">
            <div class="empty-title">How can I help you today?</div>
            <div class="empty-sub">Ask anything and start your new conversation.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    for message in st.session_state.messages:
        render_message(message["role"], message["content"])

st.markdown('<div class="footer-space"></div>', unsafe_allow_html=True)


# =========================
# INPUT + RESPONSE
# =========================
prompt = st.chat_input("Type your message...")

if prompt:
    if is_rate_limited():
        st.error("Abhi tumne bahut fast messages bheje hain. 1 minute baad fir try karo.")
        add_log("rate_limited", {"prompt": prompt})
    else:
        add_message_timestamp()

        st.session_state.messages.append({"role": "user", "content": prompt})
        add_log("message_sent", {"prompt": prompt})

        if st.session_state.chat_title == "New Chat":
            st.session_state.chat_title = prompt[:24].strip() or f"Chat {datetime.now().strftime('%H:%M:%S')}"

        save_current_chat_snapshot()

        with st.spinner("MAAN AI thinking..."):
            research_context = ""
            if should_use_research(prompt):
                research_results = run_web_research(prompt)
                research_context = format_research(research_results)

            answer = get_ai_reply(prompt, research_context)

        st.session_state.messages.append({"role": "assistant", "content": answer})
        add_log("message_reply", {"reply_preview": answer[:120]})

        save_current_chat_snapshot()
