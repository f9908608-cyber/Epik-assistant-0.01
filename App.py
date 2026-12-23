
import streamlit as st
from supabase import create_client
from PIL import Image
from google import genai

st.set_page_config(
    page_title="NEXORA AI",
    page_icon="🧠",
    layout="wide"
)

st.title("🧠 NEXORA AI")
st.subheader("Visual Memory & Voice Assistant")

# Gemini connection
gemini = None

try:
    gemini = genai.Client(
        api_key=st.secrets["GEMINI_API_KEY"]
    )
except Exception as e:
    st.error(f"Gemini connection error: {e}")

# Supabase connection
supabase = None

try:
    supabase = create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"]
    )
except Exception as e:
    st.error(f"Supabase connection error: {e}")

if supabase is None:
    st.error(
        "Supabase connection is not configured. "
        "Please check your Streamlit Secrets."
    )
    st.stop()

# Login session
if "access_token" not in st.session_state:
    st.session_state.access_token = None

if "refresh_token" not in st.session_state:
    st.session_state.refresh_token = None

if "user_id" not in st.session_state:
    st.session_state.user_id = None

# Login screen
if not st.session_state.access_token:

    st.subheader("🔐 NEXORA AI Login")

    with st.form("login_form"):
        email = st.text_input("Email address")
        password = st.text_input(
            "Password",
            type="password"
        )
        login = st.form_submit_button("Login")

    if login:
        try:
            result = supabase.auth.sign_in_with_password({
                "email": email,
                "password": password
            })

            st.session_state.access_token = (
                result.session.access_token
            )
            st.session_state.refresh_token = (
                result.session.refresh_token
            )
            st.session_state.user_id = result.user.id

            st.success("Login successful!")
            st.rerun()

        except Exception as e:
            st.error(f"Login failed: {e}")

    st.info("Use your existing Supabase email and password.")
    st.stop()

# Restore authenticated session
try:
    supabase.auth.set_session(
        st.session_state.access_token,
        st.session_state.refresh_token
    )
except Exception as e:
    st.session_state.access_token = None
    st.session_state.refresh_token = None
    st.session_state.user_id = None

    st.warning(f"Session expired. Please log in again. {e}")
    st.rerun()

st.success("You are logged in!")

# Logout
if st.button("Logout"):
    try:
        supabase.auth.sign_out()
    except Exception:
        pass

    st.session_state.access_token = None
    st.session_state.refresh_token = None
    st.session_state.user_id = None
    st.rerun()

st.divider()

# Image reading
st.subheader("📷 Visual Memory")

uploaded = st.file_uploader(
    "Upload a textbook page",
    type=["png", "jpg", "jpeg"]
)

if uploaded:
    image = Image.open(uploaded).convert("RGB")
    st.image(image, use_container_width=True)

    if st.button("Read Image with AI"):
        if gemini is None:
            st.error("Gemini API key is not configured.")
        else:
            with st.spinner("NEXORA AI is reading..."):
                try:
                    response = gemini.models.generate_content(
                        model="gemini-3.8-flash",
                        contents=[
                            "Read this image carefully. "
                            "Extract all visible text. "
                            "Preserve headings and paragraphs. "
                            "Explain unclear parts separately.",
                            image
                        ]
                    )

                    st.session_state.last_text = response.text
                    st.success("Reading completed!")

                except Exception as e:
                    st.error(f"AI reading error: {e}")

# Extracted information
if st.session_state.get("last_text"):

    st.subheader("📖 Extracted Information")

    st.text_area(
        "Your extracted text",
        value=st.session_state.last_text,
        height=300
    )

    title = st.text_input(
        "Give this note a title",
        value="My textbook notes"
    )

    if st.button("💾 Save to Knowledge Library"):
        try:
            supabase.table("knowledge_library").insert({
                "title": title,
                "file_name": uploaded.name if uploaded else "Text note",
                "extracted_text": st.session_state.last_text,
                "summary": "",
                "user_id": st.session_state.user_id
            }).execute()

            st.success("Your note has been saved!")

        except Exception as e:
            st.error(f"Could not save note: {e}")

    st.download_button(
        "Download extracted text",
        data=st.session_state.last_text,
        file_name="nexora_notes.txt"
    )

# Personal knowledge library
st.divider()
st.subheader("📚 My Knowledge Library")

try:
    notes = (
        supabase.table("knowledge_library")
        .select("id, title, file_name, extracted_text")
        .eq("user_id", st.session_state.user_id)
        .order("id", desc=True)
        .execute()
    )

    if notes.data:
        for note in notes.data:
            with st.expander(note["title"] or "Untitled note"):
                st.caption(note["file_name"] or "")
                st.write(note["extracted_text"] or "")
    else:
        st.info("Your saved notes will appear here.")

except Exception as e:
    st.error(f"Could not load your library: {e}")

st.divider()

# Voice library
st.subheader("🎙️ Voice Library")

voice_text = st.text_area(
    "Enter text for NEXORA AI to read",
    placeholder="Type something here..."
)

voice_speed = st.selectbox(
    "Voice speed",
    ["Slow", "Normal", "Fast"]
)

if st.button("🔊 Read Aloud"):
    if voice_text.strip():
        import streamlit.components.v1 as components

        speed = {
            "Slow": 0.75,
            "Normal": 1.0,
            "Fast": 1.25
        }[voice_speed]

        components.html(
            f"""
            <script>
            const text = {voice_text!r};
            const speech = new SpeechSynthesisUtterance(text);
            speech.rate = {speed};
            window.speechSynthesis.cancel();
            window.speechSynthesis.speak(speech);
            </script>
            """,
            height=50
        )
    else:
        st.warning("Please enter some text first.")

st.caption("NEXORA AI | Version 0.3")
