"""Check the configured Groq model with a non-sensitive prompt."""
from config import GROQ_API_KEY, LLM_MODEL
from langchain_groq import ChatGroq

if __name__ == "__main__":
    if not GROQ_API_KEY:
        raise SystemExit("Set GROQ_API_KEY in .env first.")
    print(ChatGroq(api_key=GROQ_API_KEY, model=LLM_MODEL).invoke("Reply with OK.").content)
