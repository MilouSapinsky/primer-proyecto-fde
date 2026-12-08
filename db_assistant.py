import os
import sqlite3
from datetime import datetime
from dotenv import load_dotenv
from google import genai
from google.genai import types  
from pydantic import BaseModel, Field

load_dotenv()
client = genai.Client()

class ThoughtAnalysis(BaseModel):
    predominant_thought: str = Field(
        description="Specify voice type'.",
    )
    core_emotion: str = Field(
        description="Primary emotion in 1-2 words.",
    )
    intensity: int = Field(
        description="Intensity from 1 to 5.",
    )
    reflective_question: str = Field(
        description="Compassionate observation questiont.",
    )

# connect to the SQLite database (or create it if it doesn't exist)
conn = sqlite3.connect('thoughts_journal.db')
cursor = conn.cursor()
cursor.execute("""
    CREATE TABLE IF NOT EXISTS analyses (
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

# prompt user for input, query the model, and store the result in the database
thought = input("Write a thought you want to observe: ")
response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=f"Analyze this thought: '{thought}'",
    config=types.GenerateContentConfig(
        system_instruction="You are a metacognitive assistant designed to help individuals reflect on their thoughts and emotions. Analyze the text neutrally and respond strictly in english",
        response_mime_type="application/json",
        response_schema=ThoughtAnalysis,
        temperature=0.2,
    )
)   

result = ThoughtAnalysis.model_validate_json(response.text)

cursor.execute("""
    INSERT INTO analyses (created_at, original_thought, predominant_thought, core_emotion, intensity, reflective_question)
    VALUES (?, ?, ?, ?, ?, ?)
    """, (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), thought, result.predominant_thought, result.core_emotion, result.intensity, result.reflective_question))
conn.commit()

print("\n--- SAVE TO SQL DATABASE ---")
print(f"Voice: {result.predominant_thought}\nCore Emotion: {result.core_emotion}\nIntensity: {result.intensity}\nReflective Question: {result.reflective_question}")

cursor.execute("SELECT COUNT(*) FROM analyses")
print(f"\nTotal entries saved in thought_jounal.db: {cursor.fetchone()[0]}")
conn.close()
