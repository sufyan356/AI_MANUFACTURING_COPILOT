from langchain_groq import ChatGroq
from dotenv import load_dotenv
import os

load_dotenv()
def get_groq_llm():

    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    if not GROQ_API_KEY:
        raise RuntimeError("Missing GROQ_API_KEY")
    
    return ChatGroq(
        api_key=GROQ_API_KEY,
        model="llama-3.1-8b-instant",
        temperature=0.0
    )