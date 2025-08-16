from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import PromptTemplate
import os 
from dotenv import load_dotenv
from utils.spinner import start_spinner_with_timer
import time
from langchain_openai import ChatOpenAI
from pathlib import Path
from agent.state import State
from langgraph.graph import START, END


load_dotenv(override=True)

llm = ChatGoogleGenerativeAI(model="gemini-2.5-pro", google_api_key=os.getenv("GEMINI_API_KEY"), temperature=0.0)


openai_llm = ChatOpenAI(
    model='gpt-4o-mini', openai_api_key=os.getenv("OPENAI_API_KEY"),
    temperature=0.2
)

def post_conversation(state: State) -> State:
    qa = state.get('qa', [])
    human_response = state.get('human_response', "")
    prompt = f"""You are managing a two-step interaction.  
                Step 1: If the user's message does NOT indicate they have already been asked about receiving a recommendation,  
                politely ask if they would like a personalized recommendation based on their spending habits and lifestyle.  
                Do not give the recommendation now.  

                Step 2: If the user's message indicates they agree (e.g., 'yes', 'sure', 'okay', 'please do', etc.),  
                respond with exactly the word **RECOMMENDATION** (all caps, no extra words).  
                If they decline, politely acknowledge and end the process.  
                Important: Do not provide any other information or context.
                you will not going to recomend you just reply with **exactly**: `RECOMMENDATION`
                Here is the user's message: {human_response}
                """
    # print("Prompt for POST_ASSESSMENT:", prompt)
    response = openai_llm.invoke(prompt, temperature=0)
    message = response.content
    if message.lower() == "recommendation":
        state['conversation'] = "RECOMMENDATION"
    qa.append({"human": human_response, "bot": message})
    state['qa'] = qa
    state['bot_response'] = message
    return state