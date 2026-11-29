import time
import streamlit as st
from google import genai
from google.genai import types

# 1. Page Setup
st.set_page_config(page_title="VYTRON", page_icon="⚡")
st.title("VYTRON")

# 2. Initialize the Gemini Client (Replace with your actual key)

client = genai.Client(api_key=st.secrets["GEMINI API KEY"])


# 3. Set your AI's personality and rules
SYSTEM_PROMPT = "You are VYTRON, an intelligent ai assistant crreated by shaurya.Keep your answer clear, helpful, and concise"

# 4. Auto-detect valid Flash models available on your API key
@st.cache_data
def get_working_models():
    available = []
    for m in client.models.list():
        name = m.name.replace("models/", "")
        if "flash" in name and "image" not in name and "audio" not in name:
            available.append(name)
    # Prefer standard flash models first
    available.sort(key=lambda x: ("lite" in x, x), reverse=False)
    return available if available else ["gemini-3.8-flash"]

# 5. Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# 6. Handle new user input
if prompt := st.chat_input("Ask me anything..."):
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
                        break  # Skip unsupported model and try next
                    else:
                        raise e
            if success:
                break

        if not success:
            full_response = "⚠️ Google's free servers are super busy right now. Please try again in a few seconds!"
            response_placeholder.markdown(full_response)

    st.session_state.messages.append({"role": "assistant", "content": full_response})
