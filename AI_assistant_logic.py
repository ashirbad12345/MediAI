import google.generativeai as genai
from dotenv import load_dotenv
import os
import pdfplumber
import SQLLITE3_DataBase

# Load environment variables
load_dotenv()
api_key = os.getenv('GEMINI_API_KEY')

if not api_key:
    raise ValueError("GEMINI_API_KEY not found. Check your .env file.")

genai.configure(api_key=api_key)


class MedicalAssistant:
    def __init__(self):
        self.chat_sessions = {}
        self.kb_text = ""
        self.load_knowledge_base()

    def load_knowledge_base(self):
        print("Loading Knowledge Base...")
        try:
            with pdfplumber.open("AI Assistant User Training Guide.pdf") as pdf:
                for page in pdf.pages:
                    self.kb_text += (page.extract_text() or "") + "\n"
            print("Knowledge Base Loaded.")
        except Exception as e:
            print(f"Error loading PDF: {e}")
            self.kb_text = ""

    def get_database_context(self):
        """Fetch latest DB data"""
        try:
            sl3 = SQLLITE3_DataBase.medi_data_base()
            data = sl3.display_table()

            if data.empty:
                return "No medicine data available in database."

            latest_date = data['Data_Saved'].iloc[0]
            filtered_rows = data[data['Data_Saved'] == latest_date]

            return filtered_rows.to_string(index=False)

        except Exception as e:
            return f"Database error: {e}"

    def build_prompt(self):
        """Dynamic system prompt"""
        db_data = self.get_database_context()

        return f"""
You are MediGrid AI Assistant.

### Behavior Rules:
- You are a helpful, conversational AI.
- Greet user if they greet you.
- Answer normally like ChatGPT.

### Data Usage Priority:
1. If medicine exists in DATABASE → use that data
2. Else if info found in KNOWLEDGE BASE → use that
3. Else → answer using general AI knowledge

### Restrictions:
- Do NOT give medical advice like prescriptions or dosage changes
- For such queries → say:
  "I am an AI Assistant and cannot provide medical advice. Please consult a doctor."

### Tone:
- Friendly, helpful, human-like
- Not robotic

### DATABASE:
{db_data}

### KNOWLEDGE BASE:
{self.kb_text}
"""

    def process_chat(self, user_msg: str, session_key="default"):
        try:
            user_msg = user_msg.strip().lower()

            # Simple greeting handling
            if user_msg in ["hi", "hello", "hey"]:
                return "Hello! How can I help you today?"

            if user_msg in ["ok", "okay", "okk"]:
                return "Yeah 👍"

            # Create new session if needed
            if session_key not in self.chat_sessions:
                model = genai.GenerativeModel(
                    model_name='gemini-2.5-flash',
                    system_instruction=self.build_prompt()
                )
                self.chat_sessions[session_key] = model.start_chat(history=[])

            chat = self.chat_sessions[session_key]

            response = chat.send_message(user_msg)
            return response.text

        except Exception as e:
            return f"Error: {str(e)}"