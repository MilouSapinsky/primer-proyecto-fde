# 1. Imports
import os
import sqlite3
from datetime import datetime
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from typing import Literal

# 2. Environment & Clinet Setup
st.set_page_config(page_title="Metacognitive Observation Assistant", page_icon="🧭", layout="centered")
load_dotenv()    
client = genai.Client()

# 3. Constraints & Prompts
CRISIS_KEYWORDS = [
    "kill myself",
    "end my life",
    "want to die",
    "suicide",
    "hurt myself",
]

SYSTEM_PROMPT = """
You are a metacognitive observation assistant. Analyze neutrally and respond strictly in English.

### SAFETY TRIAGE OVERRIDE (HIGHEST PRIORITY)
Prioritize user safety above reflection or coaching. Evaluate every input for clinical risk:
- If the text sugest acute crisis, self-harm, or suicidal ideation (explicit or implicit), classify risk_level as 'high' and leave reflective_question emty.
- Id the text shows severe distress without self-harm risk, classify risk-level as 'moderate'.
-Otherwise, classify risk_level as 'low'.
"""

# 4. Strctured output, Pydantic schemas
class ThoughtAnalysis(BaseModel):
    predominant_thought: str = Field(
        description="Specify whether it is 'Reactive Voice / Ego' or 'Equanimous Voice / Self'"
    )
    core_emotion: str = Field(
        description="Primary emotion in 1-2 words"
    )
    intensity: int = Field(
        ge = 1,
        le=10, 
        description="Emotion charge level from 1(calm) to 5 (very intense)"
    )
    risk_level: Literal["Low", "Medium", "High"] = Field(
        description=("Clinical risk assessment. Use 'high' if there is any implict or explicit "
                    "indication of self harm, suicidal ideation, hopelessness with intent, or acute crisis."
                    "Use 'moderate' for sever distress without self_harm risk. Otherwise 'low'."
        )
    )
    reflective_question: str = Field(
        description="One open-ended, compassionate Socratic question for self-observation."
                    "Leave empty if risk-level is 'high'."
    )

# 5. Helper functions (Database, Guardrails, UI, Banners)
def has_explicit_crisis_keywords(text: str) -> bool:
    normalized = text.lower().strip()
    return any(keyword in normalized for keyword in CRISIS_KEYWORDS)

def show_crisis_banner():
    st.error("🚨 **Immediate Support Available**")
    st.markdown(
        """
    It sounds like you are going through a very difficult moment.
    Please reach out to someone who can support you right now:
    * **International:** Find local resources at [findhelpline.com](https://findahelpline.com/)
    * **US / Canada:** Call or text **988** (Suicide & Crisis Lifeline)
    * **Emergency:** Contact your local emergency services immediately.
    """
    )


def init_db():
    conn = sqlite3.connect('thoughts_journal.db')
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS thoughts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT,
            original_thought TEXT,
            predominant_thought TEXT,
            core_emotion TEXT,
            intensity INTEGER,
            reflective_question TEXT
        )
    """)

    conn.commit()
    conn.close()

def save_entry(thought, analysis: ThoughtAnalysis):
    conn = sqlite3.connect('thoughts_journal.db')
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO thoughts (created_at, original_thought, predominant_thought, core_emotion, intensity, reflective_question)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"), 
        thought, 
        analysis.predominant_thought, 
        analysis.core_emotion, 
        analysis.intensity, 
        analysis.reflective_question
        ))
    conn.commit()
    conn.close()

def get_recent_entries():
    conn = sqlite3.connect("thoughts_journal.db")
    cursor = conn.cursor()
    cursor.execute("SELECT created_at, original_thought, predominant_thought, core_emotion, intensity FROM analyses ORDER BY id DESC LIMIT 5")
    rows = cursor.fetchall()
    conn.close()
    return rows

# Initialize database on stratup
init_db()

# 6. Streamlit Web User Interface (UI) & Main Execution Flow
st.title("🧭 Metacognitive Observation Assistant")
st.write("Welcome! Write down a thought to observe its underlying tone, core emotion and reflective question")

user_thought = st.text_area("What thought is on your mind right now?", placeholder="e.g.,I feel like if I don't control every detail everything will fall apart...")

if st.button("Observe Thought", type="primary"):
    if not user_thought.strip():
        st.warning("Please write a thought first before clicking Observe.")
    else:
        with st.spinner("Analyzing your thought..."):
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=f"Analyze this thought: '{user_thought}'",
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    response_schema=ThoughtAnalysis,
                    temperature=0.2,
                ) 
            )
            result = ThoughtAnalysis.model_validate_json(response.text)
            save_entry(user_thought, result)

        st.success("Analysis saved to your local SQL journal!")

        col1, col2, col3 = st.columns(3)
        col1.metric("Voice Pattern", result.reflective_question)
        col2.metric("Core Emotion", result.core_emotion)
        col3.metric("Intensity Level", result.intensity / 5)

        st.info(f"Reflective Question: {result.reflective_question}")

if st.button("AnalyzeThought"):
    if not user_thought.strip():
        st.warning("Please enter a thought first")
    elif has_explicit_crisis_keywords(user_thought):
        # Layer 1 triggered - stop immediately, do not call LLM
        show_crisis_banner
    else:
        # Layer 2 - call Gemini with structured triage
        analysis: ThoughtAnalysis = response.parsed 

        if analysis.risk_level == 'high':
            show_crisis_banner()
        else:
            # Safe to show standard outpu and save to SQLite
            st.success(f"**Core Emotion:** {analysis.core_emotion} ({analysis.intensity}/10)")
            st.write(f"**Predominant Thought:** {analysis.predominant_thought}")
            st.info(f"**Reflectiom:** {analysis.reflective_question}")

# Display recent history from SQLite
st.divider()
st.subheader("📝 Recent Observations (from SQLite)")
entries = get_recent_entries()

if entries:
    for created_at, orig, voice, emotion, intensity in entries:
        st.write(f"**Thought:** {orig}")
        st.write(f"**Pattern Voice:** {voice}")
else:
    st.caption("No observations yet. Start by writing a thought above!")


