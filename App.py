

import streamlit as st
from PIL import Image
from google import genai

st.set_page_config(
    page_title="NEXORA AI",
    page_icon="🧠",
    layout="wide"
)

st.title("🧠 NEXORA AI")
st.subheader("Visual Memory & Voice Assistant")

st.write("Upload an image and let your AI read it.")

try:
    api_key = st.secrets["GEMINI_API_KEY"]
    client = genai.Client(api_key=api_key)
except Exception:
    client = None

uploaded = st.file_uploader(
    "Upload a textbook page",
    type=["png", "jpg", "jpeg"]
)

if uploaded:
    image = Image.open(uploaded).convert("RGB")
    st.image(image, use_container_width=True)

    if st.button("Read Image with AI"):
        if client is None:
            st.error("Gemini API key is not configured.")
        else:
            with st.spinner("NEXORA AI is reading..."):
                try:
                    response = client.models.generate_content(
                        model="gemini-3.8-flash",
                        contents=[
                            "Read this image carefully. "
                            "Extract all visible text. "
                            "Preserve headings and paragraphs. "
                            "Explain unclear parts separately.",
                            image
                        ]
                    )

                    st.session_state["last_text"] = response.text
                    st.success("Reading completed!")

                except Exception as e:
                    st.error(f"AI error: {e}")

if "last_text" in st.session_state:
    st.subheader("📖 Extracted Information")

    st.text_area(
        "Your extracted text",
        value=st.session_state["last_text"],
        height=350
    )

    st.download_button(
        "Download extracted text",
        data=st.session_state["last_text"],
        file_name="nexora_notes.txt"
    )

st.divider()
st.subheader("🎙️ Voice Library")
st.info("Voice profiles will be added in a later version.")

st.subheader("📚 Knowledge Library")
st.info("Permanent information storage will be added next.")

st.caption("NEXORA AI | Version 0.2")
