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

# Path relative to this file
# prompt_path = Path(__file__).parent / "prompt_template" / "code_generator.txt"

# with open(prompt_path, "r", encoding="utf-8") as f:
#     TEMPLATE = f.read()

load_dotenv(override=True)

llm = ChatGoogleGenerativeAI(model="gemini-2.5-pro", google_api_key=os.getenv("GEMINI_API_KEY"), temperature=0.0)
openai_llm = ChatOpenAI(
    model='gpt-4o-mini', openai_api_key=os.getenv("OPENAI_API_KEY"),
    temperature=0.2
)

def generate_question(state: State) -> State:
    history = state.get("assesment_qna", [])
    qa = state.get('qa', [])
    human_response = state.get("human_response", "")
    # print("Human Response:", human_response)
    # print("Assessment Q&A History:", history)
    prompt = f"""You are collecting user lifestyle and spending habits for credit card rating.
                Already asked and answered: {history}

                Your goal:
                1. In a friendly and conversational tone, ask the user which categories (up to 5) they spend the most on from this list:
                Air Travel, Road Travel, Entertainment, Dining, Fashion, FitnessHealthcare, Shopping, Rail Travel, InsuranceInvestment.
                - Accept fewer than 5 if they prefer.
                2. If they give fewer than 5, politely ask once at the end if they want to add any other categories before moving on.
                3. After confirming the categories, ask only for the monthly spending amount for each selected category.
                4. Keep the total number of questions to a minimum while still gathering complete information.
                5. If all necessary information is already collected, reply only with: STOP
                Important: Reply with exactly STOP (in uppercase, no punctuation) when finished.
                """
    # print(prompt)
    # response = llm.invoke(prompt)
    response = openai_llm.invoke(prompt)
    question = response.content.strip()
    # print("Generated Question:", question)
    if question == "":
        response = llm.invoke(prompt)
        question = response.content.strip()

    if question.lower() == "stop":
        print("Assessment completed.")
        state['assesment'] = "Completed"
        state['conversation'] = "POST_ASSESSMENT"
        state['assessment_status'] = True
    else:
        state['assesment'] = "ongoing"
        qa.append({"human": human_response, "question": question})
        state['qa'] = qa

        history.append({"human": human_response, "question": question})
        state["assesment_qna"] = history
        # state["current_question"] = question
        state['bot_response'] = question
    return state