
import json
import streamlit as st
import streamlit.components.v1 as components
from supabase import create_client
from PIL import Image
from google import genai

st.set_page_config(
    page_title="Epik Assistant 0.1",
    page_icon="🧠",
    layout="wide"
)

st.title("🧠 Epik Assistant 0.1")
st.subheader("Visual Memory & Voice Assistant")

# Gemini connection
gemini = None

try:
    gemini = genai.Client(
        api_key=st.secrets["GEMINI_API_KEY"]
    )
except Exception:
    st.warning("Gemini is not configured. Check your Streamlit Secrets.")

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
    st.error("Please check your Supabase Streamlit Secrets.")
    st.stop()

# Login session
for key in ["access_token", "refresh_token", "user_id"]:
    if key not in st.session_state:
        st.session_state[key] = None

# Login screen
if not st.session_state.access_token:

    st.subheader("🔐 Epik Assistant Login")

    with st.form("login_form"):
        email = st.text_input("Email address")
        password = st.text_input("Password", type="password")
        login = st.form_submit_button("Login")

    if login:
        try:
            result = supabase.auth.sign_in_with_password({
                "email": email,
                "password": password
            })

            st.session_state.access_token = result.session.access_token
            st.session_state.refresh_token = result.session.refresh_token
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
except Exception:
    for key in ["access_token", "refresh_token", "user_id"]:
        st.session_state[key] = None

    st.warning("Your session expired. Please log in again.")
    st.rerun()

st.success("You are logged in!")

# Logout
if st.button("Logout"):
    try:
        supabase.auth.sign_out()
    except Exception:
        pass

    for key in ["access_token", "refresh_token", "user_id"]:
        st.session_state[key] = None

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

    if st.button("📖 Read Image with AI"):
        if gemini is None:
            st.error("Gemini API is not configured.")
        else:
            with st.spinner("Epik Assistant is reading..."):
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

                    st.session_state.last_text = response.text or ""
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
        file_name="epik_notes.txt"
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

# Voice Studio
st.divider()
st.subheader("🎙️ Epik Voice Studio")

voice_text = st.text_area(
    "Enter text for Epik Assistant to read",
    placeholder="Type English, Tamil or Hindi text here...",
    height=150,
    key="voice_text"
)

safe_text = json.dumps(voice_text).replace("<", "\\u003c")

voice_studio_html = r"""
<div style="font-family:Arial,sans-serif;color:inherit;">
  <label>🎭 Choose a voice style</label>
  <select id="tone" style="width:100%;padding:10px;margin:6px 0 14px;">
    <option value="normal">Natural</option>
    <option value="friendly">Friendly</option>
    <option value="professional">Professional</option>
    <option value="calm">Calm</option>
    <option value="energetic">Energetic</option>
    <option value="storyteller">Storyteller</option>
    <option value="cheerful">Cheerful</option>
    <option value="serious">Serious</option>
    <option value="robotic">Robotic</option>
    <option value="dramatic">Dramatic</option>
  </select>

  <label>🌍 Language</label>
  <select id="language" style="width:100%;padding:10px;margin:6px 0 14px;">
    <option value="default">Device default</option>
    <option value="en-IN">English (India)</option>
    <option value="ta-IN">Tamil</option>
    <option value="hi-IN">Hindi</option>
  </select>

  <label>🎤 Voice preference</label>
  <select id="gender" style="width:100%;padding:10px;margin:6px 0 14px;">
    <option value="any">Any available voice</option>
    <option value="female">Female (if identifiable)</option>
    <option value="male">Male (if identifiable)</option>
  </select>

  <label>🗣️ Available device voices</label>
  <select id="voice" style="width:100%;padding:10px;margin:6px 0 14px;">
    <option value="">Loading voices...</option>
  </select>

  <label>⚡ Speaking speed: <span id="speedValue">1.0</span></label>
  <input id="speed" type="range" min="0.5" max="2" step="0.1"
         value="1" style="width:100%;margin:8px 0 14px;">

  <label>🎵 Pitch: <span id="pitchValue">1.0</span></label>
  <input id="pitch" type="range" min="0.5" max="2" step="0.1"
         value="1" style="width:100%;margin:8px 0 18px;">

  <div style="display:flex;gap:10px;flex-wrap:wrap;">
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
  <p style="font-size:12px;">
    Available voices depend on your browser and device.
    Voice styles adjust speech speed and pitch; they do not clone a person.
  </p>
</div>

<script>
(function() {
    const text = __VOICE_TEXT__;
    const synth = window.speechSynthesis;

    const tone = document.getElementById("tone");
    const language = document.getElementById("language");
    const gender = document.getElementById("gender");
    const voiceSelect = document.getElementById("voice");
    const speed = document.getElementById("speed");
    const pitch = document.getElementById("pitch");
    const status = document.getElementById("status");

    if (!("speechSynthesis" in window)) {
        status.textContent = "Speech is not supported by this browser.";
        return;
    }

    let availableVoices = [];

    const toneSettings = {
        normal:       {rate: 1.0, pitch: 1.0},
        friendly:     {rate: 1.05, pitch: 1.2},
        professional: {rate: 0.95, pitch: 0.95},
        calm:         {rate: 0.8, pitch: 0.9},
        energetic:    {rate: 1.25, pitch: 1.2},
        storyteller:  {rate: 0.85, pitch: 1.1},
        cheerful:     {rate: 1.15, pitch: 1.35},
        serious:      {rate: 0.85, pitch: 0.8},
        robotic:      {rate: 1.0, pitch: 0.65},
        dramatic:     {rate: 0.75, pitch: 1.25}
    };

    function applyTone() {
        const settings = toneSettings[tone.value];
        speed.value = settings.rate;
        pitch.value = settings.pitch;
        document.getElementById("speedValue").textContent = speed.value;
        document.getElementById("pitchValue").textContent = pitch.value;
    }

    function refreshVoices() {
        availableVoices = synth.getVoices();

        const lang = language.value.toLowerCase();
        const preference = gender.value;

        let matching = availableVoices.filter(v => {
            return lang === "default" ||
                v.lang.toLowerCase().startsWith(lang.split("-")[0]);
        });

        if (preference !== "any") {
            const patterns = preference === "female"
                ? /female|woman|zira|samantha|karen|susan|heera|veena|lekha/
                : /male|man|david|mark|daniel|ravi|hemant/;

            const filtered = matching.filter(v =>
                patterns.test(v.name.toLowerCase())
            );

            if (filtered.length) matching = filtered;
        }

        voiceSelect.innerHTML = "";

        if (!matching.length) {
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

    tone.addEventListener("change", applyTone);
    language.addEventListener("change", refreshVoices);
    gender.addEventListener("change", refreshVoices);

    speed.addEventListener("input", () => {
        document.getElementById("speedValue").textContent = speed.value;
    });

    pitch.addEventListener("input", () => {
        document.getElementById("pitchValue").textContent = pitch.value;
    });

    synth.onvoiceschanged = refreshVoices;
    refreshVoices();
    applyTone();

    document.getElementById("speak").addEventListener("click", () => {
        if (!text.trim()) {
            status.textContent = "Please enter some text first.";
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
            status.textContent = "Epik Assistant is speaking...";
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
    height=650
)

st.caption("Epik Assistant 0.1 | Version 0.5")
