import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client()
thought = "I have the feeling that I am not alone in this world, and that there is a higher power guiding me."

answer = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=f"Analize this thought: '{thought}'",
    config=types.GenerateContentConfig(
        system_instruction="You are a helpful assistant that provides deep analysis of thoughts and ideas. Identify the underlying meaning, potential implications, and any philosophical or psychological insights that can be drawn from the thought. Provide a comprehensive and thoughtful response.",
        temperature=0.3,
    )
)

print("\n--- Analysis of the thought: ---")
print(answer.text)