import os
from typing import Literal
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

load_dotenv()
client = genai.Client()

class ThoughtAnalysis(BaseModel):
    predominant_thought: str = Literal["Reactive Voice / Ego", "Equanimous Voice / Self"] = Field(
        description="Specify whether it is 'Reactive Voice / Ego' or 'Equanimous Voice / Self'.",
    )
    core_emotion: str = Field(
        description="The primary emotion detected in one or two words.",
    )
    intensity: int = Field(
        ge = 1,
        le = 5,
        description="Emotional charge level from 1(very calm) to 5(very intense).",
    )
    reflective_question: str = Field(
        description="One open-ended, compassionate question to help the person observe their thought.",
    )

thought = "I have the feeling that I am not alone in this world, and that there is a higher power guiding me."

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

print("\n--- STRUCTURED RECORD ---")
print(response.text)