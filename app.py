import streamlit as st
from groq import Groq
from google import genai
from pypdf import PdfReader
import json
import re

st.set_page_config(page_title="NEXUS ACADEMY | AI Learning OS", page_icon="⚡", layout="wide", initial_sidebar_state="expanded")

groq_client = Groq(api_key=st.secrets["GROQ_API_KEY"])
gemini_client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

if "xp_points" not in st.session_state:
    st.session_state.xp_points = 100
if "topics_mastered" not in st.session_state:
    st.session_state.topics_mastered = 0
if "flashcards" not in st.session_state:
    st.session_state.flashcards = []
if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = []
if "study_notes" not in st.session_state:
    st.session_state.study_notes = ""

def call_ai(prompt_text):
    # 1. Dynamically fetch & try every active chat model on your Groq account
    try:
        all_models = [m.id for m in groq_client.models.list().data]
        chat_models = [
            m for m in all_models
            if not any(bad in m.lower() for bad in ["whisper", "guard", "tts", "embed", "vision"])
        ]
        for gm in chat_models:
            try:
                chat = groq_client.chat.completions.create(
                    messages=[{"role": "user", "content": prompt_text}],
                    model=gm
                )
                return chat.choices[0].message.content
            except Exception:
                continue
    except Exception:
        pass

    # 2. Fallback across active Gemini models
    for gem_model in ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-2.5-flash"]:
        try:
            res = gemini_client.models.generate_content(model=gem_model, contents=prompt_text)
            return res.text
        except Exception:
            continue

    return "⚠️ All AI servers are briefly busy. Please wait 10 seconds and click Generate again!"

        return f"ERROR: Groq ({groq_error}) | Gemini ({gem_err})"
        return f"ERROR: {err}"


with st.sidebar:
    st.title("⚡ NEXUS CONTROL")
    st.caption("Customize your AI Learning Workspace")
    st.divider()
    edu_level = st.selectbox("🎓 Academic Level", ["Engineering / University", "Class 11–12 (Science/Commerce)", "Class 8–10 (Foundation)", "Competitive Exams (GATE/JEE/UPSC)"])
    language = st.selectbox("🌐 Explanation Language", ["English", "Hinglish", "Hindi", "Gujarati"])
    depth = st.select_slider("🧠 Explanation Depth", options=["Quick Crash", "Exam Ready", "Deep Mastery"], value="Exam Ready")
    st.divider()
    st.subheader("🏆 Scholar Rank")
    level_num = (st.session_state.xp_points // 500) + 1
    st.progress(min((st.session_state.xp_points % 500) / 500, 1.0))
    st.write(f"**Level {level_num}** • `{st.session_state.xp_points} XP`")

with st.container(border=True):
    st.title("⚡ NEXUS ACADEMY — AI Learning OS")
    st.write("Turn any syllabus topic or PDF chapter into structured cheat-sheets, active-recall flashcards, and live scored mock tests.")

m1, m2, m3, m4 = st.columns(4)
m1.metric("⚡ Study XP", f"{st.session_state.xp_points} XP", "+50 per topic")
m2.metric("📚 Topics Mastered", st.session_state.topics_mastered)
m3.metric("🗂️ Active Flashcards", len(st.session_state.flashcards))
m4.metric("🌐 Active Language", language)

with st.container(border=True):
    st.subheader("📥 Step 1: Load Your Topic or Notes PDF")
    col_in1, col_in2 = st.columns([1.3, 1])
    with col_in1:
        topic_input = st.text_input("Enter Any Chapter, Concept, or Formula:", placeholder="e.g., Operating System Deadlocks, Thermodynamics")
    with col_in2:
        pdf_file = st.file_uploader("Or Upload Notes PDF (Optional):", type=["pdf"])

    source_material = ""
    if pdf_file is not None:
        reader = PdfReader(pdf_file)
        extracted = "".join([p.extract_text() or "" for p in reader.pages])
        if len(extracted.strip()) > 30:
            source_material = f"PDF Content:\n{extracted[:8000]}"
            st.success(f"Loaded {pdf_file.name} ({len(reader.pages)} pages)")
        else:
            st.warning("Scanned PDF detected—type the chapter name in the left box instead!")
    elif topic_input.strip():
        source_material = f"Topic: {topic_input.strip()}"

    if st.button("🚀 GENERATE COMPLETE STUDY WORKSPACE", type="primary", use_container_width=True):
        if not source_material:
            st.warning("Please enter a topic name or upload a text PDF first!")
        else:
            with st.status("⚡ Building your Study Workspace...", expanded=True) as status:
                st.write("📘 Writing structured exam cheat-sheet...")
                notes_prompt = f"Act as an elite professor for {edu_level}. Create a structured '{depth}' study guide in {language} based on:\n{source_material}\n\nInclude: 1) Core Concept Intuition, 2) Key Formulas / Rules / Definitions, 3) Most Likely University/Board Exam Questions with Point-Wise Answers, and 4) Common Exam Mistakes to Avoid."
                st.session_state.study_notes = call_ai(notes_prompt)

                st.write("🗂️ Creating active-recall flashcards...")
                fc_prompt = f"Based on:\n{source_material}\nCreate 4 active-recall flashcards in {language} for {edu_level}. Return ONLY valid JSON as a list of objects with keys 'q' and 'a'."
                raw_fc = call_ai(fc_prompt)
                try:
                    match = re.search(r"\[.*\]", raw_fc, re.DOTALL)
                    st.session_state.flashcards = json.loads(match.group(0)) if match else []
                except Exception:
                    st.session_state.flashcards = []

                st.write("🎯 Generating scored mock test...")
                qz_prompt = f"Based on:\n{source_material}\nCreate 4 challenging multiple-choice questions in {language} for {edu_level}. Return ONLY valid JSON as a list of objects with keys 'question', 'options' (list of 4 strings), 'answer' (exact string matching one option), and 'explanation'."
                raw_qz = call_ai(qz_prompt)
                try:
                    match_q = re.search(r"\[.*\]", raw_qz, re.DOTALL)
                    st.session_state.quiz_data = json.loads(match_q.group(0)) if match_q else []
                except Exception:
                    st.session_state.quiz_data = []

                st.session_state.topics_mastered += 1
                st.session_state.xp_points += 50
                status.update(label="✅ Study Workspace Ready!", state="complete", expanded=False)
            st.rerun()

if st.session_state.study_notes:
    tab_notes, tab_cards, tab_quiz, tab_tutor = st.tabs(["📘 Smart Cheat-Sheet", "🗂️ Active-Recall Flashcards", "🎯 Interactive Mock Test", "🤖 1-on-1 AI Doubt Tutor"])

    with tab_notes:
        with st.container(border=True):
            st.markdown(st.session_state.study_notes)
        st.download_button(label="📥 Download Revision Cheat-Sheet (.txt)", data=st.session_state.study_notes, file_name="Nexus_Academy_Notes.txt", mime="text/plain", use_container_width=True)

    with tab_cards:
        st.subheader("🗂️ Test Yourself Before Revealing the Answer")
        if st.session_state.flashcards:
            cols = st.columns(2)
            for idx, card in enumerate(st.session_state.flashcards):
                with cols[idx % 2]:
                    with st.container(border=True):
                        st.caption(f"FLASHCARD #{idx + 1}")
                        st.markdown(f"**{card.get('q', '')}**")
                        with st.expander("👁️ Reveal Answer"):
                            st.info(card.get("a", ""))
        else:
            st.info("Click 'Generate Complete Study Workspace' above to create flashcards.")

    with tab_quiz:
        st.subheader("🎯 Live Scored Mock Test (+25 XP per correct answer)")
        if st.session_state.quiz_data:
            with st.form("nexus_quiz_form"):
                user_answers = {}
                for i, item in enumerate(st.session_state.quiz_data):
                    with st.container(border=True):
                        st.markdown(f"**Q{i + 1}. {item['question']}**")
                        user_answers[i] = st.radio(f"Options for Q{i + 1}", item["options"], key=f"q_radio_{i}", label_visibility="collapsed")
                submitted = st.form_submit_button("✅ Submit & Grade My Test", type="primary", use_container_width=True)

            if submitted:
                score = 0
                for i, item in enumerate(st.session_state.quiz_data):
                    if user_answers[i] == item["answer"]:
                        score += 1
                        st.success(f"✅ **Q{i + 1} Correct!** {item.get('explanation', '')}")
                    else:
                        st.error(f"❌ **Q{i + 1} Incorrect.** Correct Answer: **{item['answer']}** — {item.get('explanation', '')}")
                earned = score * 25
                st.session_state.xp_points += earned
                st.balloons()
                st.info(f"🏆 **Final Score: {score}/{len(st.session_state.quiz_data)}** — You earned **+{earned} Study XP!**")
        else:
            st.info("Generate a topic above to unlock your live mock test.")

    with tab_tutor:
        st.subheader("🤖 Ask Any Follow-Up Doubt About This Topic")
        doubt = st.text_input("What part is still confusing?", placeholder="e.g., Give me a real-life example or solve a numerical on this...")
        if st.button("💡 Ask Tutor", type="primary", use_container_width=True):
            if doubt.strip():
                with st.spinner("Tutor is explaining..."):
                    tutor_prompt = f"You are a patient, brilliant personal tutor for {edu_level}. Answer this student's doubt in {language} using the context of their study notes:\n\nNotes Context:\n{st.session_state.study_notes[:4000]}\n\nStudent Doubt: {doubt}"
                    with st.container(border=True):
                        st.markdown(call_ai(tutor_prompt))
            else:
                st.warning("Type your question first!")
