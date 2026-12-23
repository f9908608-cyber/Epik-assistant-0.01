
import streamlit as st
from PIL import Image

st.set_page_config(
    page_title="NEXORA AI",
    page_icon="🧠",
    layout="wide"
)

st.title("🧠 NEXORA AI")
st.subheader("Visual Memory & Voice Assistant")

st.write(
    "Upload images, organize information "
    "and build your personal AI library."
)

st.divider()

st.header("📸 Image Reader")

uploaded_file = st.file_uploader(
    "Upload a textbook page or image",
    type=["png", "jpg", "jpeg"]
)

if uploaded_file:
    image = Image.open(uploaded_file)

    st.image(
        image,
        caption="Your uploaded image",
        use_container_width=True
    )

    st.success("Image uploaded successfully!")

    st.info(
        "Image recognition and permanent storage "
        "will be connected in the next development stage."
    )

st.divider()

st.header("🎙️ Voice Library")

st.write("Your saved voice profiles will appear here.")

st.divider()

st.header("📚 My Knowledge Library")

st.write("Your saved documents will appear here.")

st.caption("NEXORA AI | Version 0.1")
