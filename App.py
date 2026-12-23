
import json
import streamlit as st
import streamlit.components.v1 as components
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

# NEXORA AI Voice Studio
st.divider()
st.subheader("🎙️ NEXORA AI Voice Studio")

voice_text = st.text_area(
    "Enter text for NEXORA AI to read",
    placeholder="Type English, Tamil or Hindi text here...",
    height=150,
    key="voice_text"
)

# Safely pass text into JavaScript
safe_text = json.dumps(voice_text).replace("<", "\\u003c")

voice_studio_html = """
<div style="font-family:Arial,sans-serif;color:inherit;">
  <label for="language">🌍 Language</label>
  <select id="language" style="width:100%;padding:10px;margin:6px 0 14px;">
    <option value="default">Device default</option>
    <option value="en">English</option>
    <option value="ta">Tamil</option>
    <option value="hi">Hindi</option>
  </select>

  <label for="gender">🎤 Voice preference</label>
  <select id="gender" style="width:100%;padding:10px;margin:6px 0 14px;">
    <option value="any">Any available voice</option>
    <option value="female">Female (if identifiable)</option>
    <option value="male">Male (if identifiable)</option>
  </select>

  <label for="voice">🗣️ Available voices</label>
  <select id="voice" style="width:100%;padding:10px;margin:6px 0 14px;">
    <option value="">Loading voices...</option>
  </select>

  <label for="speed">⚡ Speaking speed: <span id="speedValue">1.0</span></label>
  <input id="speed" type="range" min="0.5" max="2" step="0.1"
         value="1" style="width:100%;margin:8px 0 14px;">

  <label for="pitch">🎵 Voice pitch: <span id="pitchValue">1.0</span></label>
  <input id="pitch" type="range" min="0.5" max="2" step="0.1"
         value="1" style="width:100%;margin:8px 0 18px;">

  <div style="display:flex;gap:10px;">
    <button id="speak" style="padding:11px 18px;cursor:pointer;">
      🔊 Speak
    </button>
    <button id="stop" style="padding:11px 18px;cursor:pointer;">
      ■ Stop
    </button>
  </div>

  <p id="status" aria-live="polite" style="margin-top:12px;">
    Ready to speak.
  </p>
</div>

<script>
(function() {
    const text = __VOICE_TEXT__;
    const synth = window.speechSynthesis;

    const language = document.getElementById("language");
    const gender = document.getElementById("gender");
    const voiceSelect = document.getElementById("voice");
    const speed = document.getElementById("speed");
    const pitch = document.getElementById("pitch");
    const status = document.getElementById("status");

    let availableVoices = [];

    function refreshVoices() {
        availableVoices = synth.getVoices();

        const lang = language.value;
        const preference = gender.value;

        let matching = availableVoices.filter(v => {
            return lang === "default" ||
                v.lang.toLowerCase().startsWith(lang);
        });

        if (preference !== "any") {
            const filtered = matching.filter(v => {
                const name = v.name.toLowerCase();
                if (preference === "female") {
                    return /female|woman|zira|samantha|karen|susan|heera|veena|lekha/.test(name);
                }
                return /male|man|david|mark|daniel|ravi|hemant/.test(name);
            });

            if (filtered.length > 0) {
                matching = filtered;
            }
        }

        voiceSelect.innerHTML = "";

        if (matching.length === 0) {
            const option = document.createElement("option");
            option.textContent = "No matching voice found";
            option.value = "";
            voiceSelect.appendChild(option);
            return;
        }

        matching.forEach(v => {
            const option = document.createElement("option");
            option.value = availableVoices.indexOf(v);
            option.textContent = v.name + " (" + v.lang + ")";
            voiceSelect.appendChild(option);
        });
    }

    speed.addEventListener("input", () => {
        document.getElementById("speedValue").textContent = speed.value;
    });

    pitch.addEventListener("input", () => {
        document.getElementById("pitchValue").textContent = pitch.value;
    });

    language.addEventListener("change", refreshVoices);
    gender.addEventListener("change", refreshVoices);

    if ("onvoiceschanged" in synth) {
        synth.onvoiceschanged = refreshVoices;
    }

    refreshVoices();

    document.getElementById("speak").addEventListener("click", () => {
        if (!text.trim()) {
            status.textContent = "Please enter some text first.";
            return;
        }

        if (!("speechSynthesis" in window)) {
            status.textContent = "Speech is not supported by this browser.";
            return;
        }

        synth.cancel();

        const utterance = new SpeechSynthesisUtterance(text);
        const selectedLanguage = language.value;

        if (selectedLanguage !== "default") {
            utterance.lang = selectedLanguage;
        }

        utterance.rate = Number(speed.value);
        utterance.pitch = Number(pitch.value);

        const selectedVoice = availableVoices[
            Number(voiceSelect.value)
        ];

        if (selectedVoice) {
            utterance.voice = selectedVoice;
            utterance.lang = selectedVoice.lang;
        }

        utterance.onstart = () => {
            status.textContent = "NEXORA AI is speaking...";
        };

        utterance.onend = () => {
            status.textContent = "Finished speaking.";
        };

        utterance.onerror = (event) => {
            status.textContent = "Speech error: " + event.error;
        };

        synth.speak(utterance);
    });

    document.getElementById("stop").addEventListener("click", () => {
        synth.cancel();
        status.textContent = "Speech stopped.";
    });
})();
</script>
"""

components.html(
    voice_studio_html.replace("__VOICE_TEXT__", safe_text),
    height=440
)

st.caption("NEXORA AI | Version 0.4")
