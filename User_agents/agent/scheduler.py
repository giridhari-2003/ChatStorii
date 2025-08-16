from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import PromptTemplate
import os 
from dotenv import load_dotenv
from utils.spinner import start_spinner_with_timer
import time
from langchain_openai import ChatOpenAI
from pathlib import Path
import psycopg2
from agent.state import State
from langgraph.graph import START, END

# # Path relative to this file
# prompt_path = Path(__file__).parent / "prompt_template" / "code_generator.txt"

# with open(prompt_path, "r", encoding="utf-8") as f:
#     TEMPLATE = f.read()

load_dotenv(override=True)

llm = ChatGoogleGenerativeAI(model="gemini-2.5-pro", google_api_key=os.getenv("GEMINI_API_KEY"), temperature=0.0)
openai_llm = ChatOpenAI(
    model='gpt-4o-mini', openai_api_key=os.getenv("OPENAI_API_KEY"),
    temperature=0.2
)



def call_schudler(state: State) -> State:
    """    This node is used to schedule a call with the user.
    It initializes the state and sets the first question.
    """
    top_cards = state.get("top_cards", [])

    prompt = f""" you are a friendly and professional voice assistant for CardStorii. you have to schudele a call with the user.
    based on the top cards: {top_cards}, ask the user for their preferred date and time for the call. and for which card they want to schedule the call.
    """
    response = openai_llm.invoke(prompt)
    question = response.content.strip()
    print("Generated Question for Call Scheduling:", question)
   
    return state