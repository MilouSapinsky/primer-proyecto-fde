# primer-proyecto-fde

# Metacognitive Observation Assistant (AI + SQL Prototype)

A lightweight, privacy-first command-line application that helps users observe and categorize everyday thoughts using Large Language Models (LLMs), structured outputs, and local SQL persistence.

---

## 1. User Problem & Context
People engaging in self-reflection or journaling often write unstructured, emotionally charged notes. Reviewing these notes later to spot recurring cognitive patterns (such as reactive vs. equanimous thinking) takes significant time and mental effort.

**Goal:** Build a fast, low-friction tool that extracts structured emotional metadata from a raw thought and stores it locally so users can track patterns over time.

---

## 2. Architecture & Technical Stack
* **Language:** Python 3
* **LLM & SDK:** Google Gemini (`gemini-3.5-flash-lite`) via the official `google-genai` SDK
* **Structured Validation:** `Pydantic` (`BaseModel` + `response_schema`) to guarantee reliable JSON outputs
* **Database:** `SQLite` (built-in local relational storage)
* **Security:** `python-dotenv` + `.gitignore` rules to isolate API keys and local user journals

---

## 3. FDE Engeneering Decisions (Trade-offs)
* **Why Structured Outputs('Pydantic') instead of free text?**
    Free-form AI essays cannot be reliably queried or charted later. Enforcing a strcit schema ('predominant_thought', 'core_emotion', 'intensity', 'reflective_quiestion') ensures 100% compatibility with SQL columns.
* **Why SQLite instead of a cloud database?**
    For an early-stage prototype handling personal reflections, keeping data in a local `.db` file eliminates server costs, reduces latency, and ensures sensitive journal entries never leave the user's machine.
* **Scope Boundary (Safety & Ethics):**
    The system is explicitly prompted as a neutral **observation mirror** ("reflective question") rather than a diagnostic or clinical authority.

---

## 4. How to Run Locally

1. **Clone the repository and enter the folder:**
   ```bash
   git clone https://github.com
   cd primer-proyecto-fde
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install google-genai pydantic python-dotenv
   ```

4. **Set up your API key:**
   Create a `.env` file in the root folder and add:
   ```text
   GEMINI_API_KEY=your_api_key_here
   ```

5. **Run the assistant:**
   ```bash
   python db_assistant.py
   ```


## 5. Next Steps (Roadmap)
* [ ] Add a clean web interface using **Streamlit**
* [ ] Build a SQL summary view to display weekly emotion and intensity trends
* [ ] Implement a safety guardrail filter for acute distress keywords

