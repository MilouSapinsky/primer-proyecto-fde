import os
import sqlite3
from datetime import datetime
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from typing import Literal


CRISIS_KEYWORDS = [
    "kill myself",
    "end my life",
    "want to die",
    "suicide",
    "hurt myself",
]

def has_explicit_crisis_keywords(text: str) -> bool:
    normalized = text.lower().strip()
    return any(keyword in normalized for keyword in CRISIS_KEYWORDS)

# Page configuration and API setup
st.set_page_config(page_title="Metacognitive Observation Assistant", page_icon="🧭", layout="centered")
load_dotenv()    
client = genai.Client()

# Strctured output schema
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
        description="One open-ended, compassionate question for self-observation."
                    "Leave empty if risk-level is 'highi'."
    )

# Database helper functions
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

# Web User Interface (UI)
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
                    system_instruction="You are a metacognitive observation assistant. Analyze neutrally and respond strictly in English",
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


