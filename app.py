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
import pandas as pd

# 2. Environment & Clinet Setup
st.set_page_config(page_title="Metacognitive Observation Assistant", page_icon="🧭", layout="centered")
load_dotenv()    
client = genai.Client()

DB_PATH = "thoughts_journal.db"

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
- If the text suggest acute crisis, self-harm, or suicidal ideation (explicit or implicit), classify risk_level as 'high' and leave reflective_question empty.
- If the text shows severe distress without self-harm risk, classify risk-level as 'medium'.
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
        le=5, 
        description="Emotion charge level from 1(calm) to 5 (very intense)"
    )
    risk_level: Literal["low", "medium", "high"] = Field(
        description=("Clinical risk assessment. Use 'high' if there is any implict or explicit "
                    "indication of self harm, suicidal ideation, hopelessness with intent, or acute crisis."
                    "Use 'moderate' for severe distress without self_harm risk. Otherwise 'low'."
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
    * **International:** Find local resources at [findahelpline.com](https://findahelpline.com/)
    * **US / Canada:** Call or text **988** (Suicide & Crisis Lifeline)
    * **Emergency:** Contact your local emergency services immediately.
    """
    )


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS thoughts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT,
                original_thought TEXT,
                predominant_thought TEXT,
                core_emotion TEXT,
                intensity INTEGER,
                reflective_question TEXT
            )
            """
    )


def save_entry(thought, analysis: ThoughtAnalysis):
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
            """
            INSERT INTO thoughts (
            created_at, original_thought, 
            predominant_thought, 
            core_emotion, intensity, 
            reflective_question)
            VALUES (?, ?, ?, ?, ?, ?)
            """, 
            (
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"), 
                thought, 
                analysis.predominant_thought, 
                analysis.core_emotion.strip().title(), 
                analysis.intensity, 
                analysis.reflective_question
            ),
        )
  
def get_recent_entries():
    with sqlite3.connect(DB_PATH) as conn:
        cursor= conn.execute(
        """
        SELECT created_at, original_thought, predominant_thought, core_emotion, intensity 
        FROM thoughts 
        ORDER BY id DESC 
        LIMIT 5
        """
    )
    
    return cursor.fetchall()

# Load_analyses_df()
def load_analyses_df(db_path: str = DB_PATH) -> pd.DataFrame:
    try:
        with sqlite3.connect(db_path) as conn:
            df = pd.read_sql_query(
                "SELECT rowid as entry_number, * FROM thoughts ORDER BY rowid ASC",
                conn,
            )
    except Exception:
        return pd.DataFrame()
    if not df.empty and "core_emotion" in df.columns:
        df["core_emotion"] = df["core_emotion"].astype(str).str.strip().str.title()
    return df


# Initialize database on stratup
init_db()

# 6. Streamlit Web User Interface (UI) & Main Execution Flow
st.title("🧭 Metacognitive Observation Assistant")
st.write("Welcome! Write down a thought to observe its underlying tone, core emotion and reflective question")

user_thought = st.text_area("What thought is on your mind right now?", placeholder="e.g.,I feel like if I don't control every detail everything will fall apart...")

if st.button("Observe Thought", type="primary"):
    if not user_thought.strip():
        st.warning("Please write a thought first before clicking Observe.")
    elif has_explicit_crisis_keywords(user_thought):
        show_crisis_banner()
    else:
        with st.spinner ("Analyzing your thought..."): 
            try:
                response = client.models.generate_content(
                    model ="gemini-3.5-flash-lite",
                    contents=f"Analyze this thought: '{user_thought}'",
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_PROMPT,
                        response_mime_type="application/json",
                        response_schema=ThoughtAnalysis,
                        temperature=0.2,
                    ),
                )
                result = ThoughtAnalysis.model_validate_json(response.text)
            except Exception as e:
                st.error(f"Could not complete analysis: {e}")
                st.stop()

       # Check clinical risk before saving to sqlite
        if result.risk_level == "high":
            show_crisis_banner()
        else:
            save_entry(user_thought, result)
            st.success("Analysis saved to your local SQL journal!")

        col1, col2, col3 = st.columns(3)
        col1.metric("Voice Pattern", result.predominant_thought)
        col2.metric("Core Emotion", result.core_emotion.strip().title())
        col3.metric("Intensity Level", f"{result.intensity}/ 5")

        st.info(f"Reflective Question: {result.reflective_question}")


# Display recent history from SQLite
st.divider()
st.subheader("📝 Recent Observations (from SQLite)")
entries = get_recent_entries()

if entries:
    for created_at, orig, voice, emotion, intensity in entries:
        st.markdown(f"**{created_at}** -*{voice}* | **{emotion}** ({intensity} / 5")
        st.write(f"**Thought:** {orig}")
        st.write(f"**Pattern Voice:** {voice}")
else:
    st.caption("No observations yet. Start by writing a thought above!")

with st.expander("📊 View full Journal Table"):
    df= load_analyses_df()
    if not df.empty:
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.caption("No entries recorded yet.")


