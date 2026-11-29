import time
import base64
import streamlit as st
from google import genai
from google.genai import types

# 1. Page Setup (Uses your logo as the browser tab icon too!)
st.set_page_config(
    page_title="VYTRON AI",
    page_icon="logo.png",
    layout="centered"
)

# 2. Custom Dark Cyber-Blue Theme & Wallpaper Styling
def set_custom_style(image_file):
    with open(image_file, "rb") as f:
        encoded = base64.b64encode(f.read()).decode()
    st.markdown(
        f"""
        <style>        /* Make bottom chat input container dark to match */
        [data-testid="stBottom"], [data-testid="stBottom"] > div {{
            background-color: #020611 !important;
        }}

        /* Dark futuristic background with subtle watermark wallpaper */
        .stApp {{
            background: radial-gradient(circle at top, #071938 0%, #020611 75%);
            color: #E2F1FF;
        }}
        /* Faint watermark wallpaper in the background */
        .stApp::before {{
            content: "";
            position: fixed;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            width: 480px;
            height: 480px;
            background-image: url("data:image/png;base64,{encoded}");
            background-size: contain;
            background-repeat: no-repeat;
            background-position: center;
            opacity: 0.08;
            pointer-events: none;
            z-index: 0;
        }}
        /* Glowing hero logo container at the top */
        .hero-logo {{
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            margin-bottom: 1.5rem;
        }}
        .hero-logo img {{
            width: 240px;
            border-radius: 20px;
            box-shadow: 0 0 30px rgba(0, 162, 255, 0.55);
            animation: pulseGlow 3s infinite alternate;
        }}
        @keyframes pulseGlow {{
            from {{ box-shadow: 0 0 18px rgba(0, 162, 255, 0.4); }}
            to {{ box-shadow: 0 0 40px rgba(0, 210, 255, 0.85); }}
        }}
        </style>
        <div class="hero-logo">
            <img src="data:image/png;base64,{encoded}" alt="VYTRON AI">
        </div>
        """,
        unsafe_allow_html=True,
    )

try:
    set_custom_style("logo.png")
except FileNotFoundError:
    st.title("⚡ VYTRON AI")

# 3. Initialize the Gemini Client
client = genai.Client(api_key=st.secrets["GEMINI API KEY"])

# 4. Set VYTRON's personality and rules
SYSTEM_PROMPT = "You are VYTRON AI, an intelligent AI assistant created by Shaurya. Keep your answers clear, helpful, and concise."

# 5. Auto-detect valid Flash models
@st.cache_data
def get_working_models():
    available = []
    for m in client.models.list():
        name = m.name.replace("models/", "")
        if "flash" in name and "image" not in name and "audio" not in name:
            available.append(name)
    available.sort(key=lambda x: ("lite" in x, x), reverse=False)
    return available if available else ["gemini-3.8-flash"]

# 6. Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# 7. Handle new user input
if prompt := st.chat_input("Ask VYTRON AI anything..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        response_placeholder = st.empty()
        full_response = ""

        formatted_history = [
            types.Content(
                role="user" if m["role"] == "user" else "model",
                parts=[types.Part.from_text(text=m["content"])]
            )
            for m in st.session_state.messages
        ]

        models_to_try = get_working_models()
        success = False

        for model_name in models_to_try:
            for attempt in range(2):
                try:
                    response = client.models.generate_content_stream(
                        model=model_name,
                        contents=formatted_history,
                        config=types.GenerateContentConfig(
                            system_instruction=SYSTEM_PROMPT,
                        ),
                    )
                    for chunk in response:
                        full_response += chunk.text
                        response_placeholder.markdown(full_response + "▌")
                    response_placeholder.markdown(full_response)
                    success = True
                    break
                except Exception as e:
                    err = str(e)
                    if "503" in err or "UNAVAILABLE" in err:
                        response_placeholder.markdown(f"*Server busy on `{model_name}`, retrying...*")
                        time.sleep(2)
                    elif "404" in err or "NOT_FOUND" in err:
                        break
                    else:
                        raise e
            if success:
                break

        if not success:
            full_response = "⚠️ VYTRON's servers are momentarily busy. Please try again in a few seconds!"
            response_placeholder.markdown(full_response)

    st.session_state.messages.append({"role": "assistant", "content": full_response})
