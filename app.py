import io
import time
import base64
import streamlit as st
from gtts import gTTS
from google import genai
from google.genai import types

# 1. Page Setup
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
        <style>
        .stApp {{
            background: radial-gradient(circle at top, #071938 0%, #020611 75%);
            color: #E2F1FF;
        }}
        [data-testid="stBottom"], [data-testid="stBottom"] > div {{
            background-color: #020611 !important;
        }}
        [data-testid="stChatInput"], [data-testid="stChatInput"] > div {{
            background-color: #0b2249 !important;
            border: 1px solid #00a2ff !important;
        }}
        [data-testid="stChatInput"] textarea {{
            color: #ffffff !important;
            caret-color: #00d2ff !important;
        }}
        [data-testid="stChatInput"] textarea::placeholder {{
            color: #8ab4f8 !important;
        }}
        [data-testid="stChatMessage"] {{
            background-color: rgba(11, 34, 73, 0.75) !important;
            border: 1px solid rgba(0, 162, 255, 0.35) !important;
            border-radius: 15px !important;
            padding: 12px !important;
        }}
        [data-testid="stChatMessage"] p,
        [data-testid="stChatMessage"] li,
        [data-testid="stChatMessage"] span,
        [data-testid="stChatMessage"] div {{
            color: #F0F7FF !important;
        }}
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
        .hero-logo {{
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            margin-bottom: 1rem;
        }}
        .hero-logo img {{
            width: 200px;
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

# 3. Initialize Gemini Client
client = genai.Client(api_key=st.secrets["GEMINI API KEY"])

# 4. VYTRON Personality
SYSTEM_PROMPT = (
    "You are VYTRON AI, an intelligent multimodal voice, vision, and document assistant created by Shaurya. "
    "You can see images, solve problems from photos, and summarize or answer questions from PDF documents. "
    "Keep your answers clear, natural, and concise."
)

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

# Helper: Convert text reply into spoken audio bytes
def speak_text(text):
    clean_text = text.replace("*", "").replace("#", "").replace("`", "")
    tts = gTTS(text=clean_text, lang="en", tld="co.in")
    audio_fp = io.BytesIO()
    tts.write_to_fp(audio_fp)
    audio_fp.seek(0)
    return audio_fp.read()

# 6. Voice & Controls Bar
col1, col2 = st.columns(2)
with col1:
    voice_audio = st.audio_input("🎙️ Tap mic to speak to VYTRON")
with col2:
    voice_reply_enabled = st.toggle("🔊 Voice Reply", value=True)
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.last_audio_id = None
        st.rerun()

# 7. Camera, Photo & PDF Attachment Drawer
analyze_now = False
with st.expander("📎 Attach Photo, Camera, or PDF"):
    uploaded_file = st.file_uploader(
        "Upload a Photo or PDF document",
        type=["png", "jpg", "jpeg", "webp", "pdf"]
    )
    camera_photo = st.camera_input("Or snap a live photo with your camera")
    if uploaded_file is not None or camera_photo is not None:
        analyze_now = st.button("🔍 Analyze Attachment Now", use_container_width=True)

# 8. Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "last_audio_id" not in st.session_state:
    st.session_state.last_audio_id = None

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# 9. Capture typed text, voice, or quick-analyze button
text_prompt = st.chat_input("Ask VYTRON AI anything...")
new_voice_bytes = None

if voice_audio is not None:
    audio_bytes = voice_audio.getvalue()
    audio_id = hash(audio_bytes)
    if audio_id != st.session_state.last_audio_id:
        st.session_state.last_audio_id = audio_id
        new_voice_bytes = audio_bytes

# Check if a file or camera photo is currently attached
active_file = camera_photo if camera_photo is not None else uploaded_file

# 10. Process user request
if text_prompt or new_voice_bytes or analyze_now:
    # Build display label for user's message
    attachment_label = ""
    if active_file is not None:
        attachment_label = f"📎 *[{active_file.name}]*\n\n"

    if text_prompt:
        user_display = attachment_label + text_prompt
    elif new_voice_bytes:
        user_display = attachment_label + "🎙️ *[Voice Message]*"
    else:
        user_display = attachment_label + "Please analyze and explain this attachment."

    st.session_state.messages.append({"role": "user", "content": user_display})
    with st.chat_message("user"):
        st.markdown(user_display)

    with st.chat_message("assistant"):
        response_placeholder = st.empty()
        full_response = ""

        # Build conversation history
        formatted_history = []
        for idx, m in enumerate(st.session_state.messages):
            is_latest = (idx == len(st.session_state.messages) - 1)
            if is_latest:
                parts = []
                # Attach Photo or PDF bytes if present
                if active_file is not None:
                    file_bytes = active_file.getvalue()
                    mime_type = active_file.type or "image/jpeg"
                    parts.append(types.Part.from_bytes(data=file_bytes, mime_type=mime_type))
                # Attach Voice bytes if present
                if new_voice_bytes is not None:
                    parts.append(types.Part.from_bytes(data=new_voice_bytes, mime_type="audio/wav"))
                    parts.append(types.Part.from_text(text="Listen to my voice message and answer based on any attached image or document."))
                elif text_prompt:
                    parts.append(types.Part.from_text(text=text_prompt))
                else:
                    parts.append(types.Part.from_text(text="Analyze this image or PDF document clearly and explain the key points."))

                formatted_history.append(types.Content(role="user", parts=parts))
            else:
                formatted_history.append(
                    types.Content(
                        role="user" if m["role"] == "user" else "model",
                        parts=[types.Part.from_text(text=m["content"])]
                    )
                )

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
                 elif "429" in err or "RESOURCE_EXHAUSTED" in err:
                     response_placeholder.markdown(f"*Free quota limit reached on `{model_name}`, trying backup...*")
                     time.sleep(2)
                     break
                 elif "404" in err or "NOT_FOUND" in err:
                     break
                 else:
                     full_response = f"⚠️ Error: {err}"
                     response_placeholder.markdown(full_response)
                     success = True
                     break
         if success:
                     break 
    if not success:
            full_response = "⚠️ VYTRON's servers are momentarily busy. Please try again in a few seconds!"
            response_placeholder.markdown(full_response)
        elif voice_reply_enabled and full_response:
            try:
                audio_reply = speak_text(full_response)
                st.audio(audio_reply, format="audio/mp3", autoplay=True)
            except Exception:
                pass

    st.session_state.messages.append({"role": "assistant", "content": full_response})
