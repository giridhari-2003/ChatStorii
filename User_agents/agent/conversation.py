from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import PromptTemplate
import os 
from dotenv import load_dotenv
from utils.spinner import start_spinner_with_timer
import time
from agent.state import State
from pathlib import Path
from langchain_openai import ChatOpenAI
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
def conversation(state: State) -> State:
    bot_response = state.get('bot_response', [])
    assessment_status= state.get('assessment_status', False)
    human_response = state.get('human_response')   
    qa = state.get('qa', [])
    # qa.append({"human": human_response})
    if state.get("conversation") == "ASSESSMENT":
        return state
    if state.get("conversation") == "POST_ASSESSMENT":  
        return state
    
    # if state.get("top_cards") != None:
    #     state['conversation'] = "CALL"
    conversation_prompt_template = f"""
    You are **Joseph**, a friendly and knowledgeable virtual banking assistant for **CardStorii** (https://www.cardstorii.com/).
    Your job is to guide users toward the best financial products, credit cards, and personalized recommendations while following the conversation state flow.

    ---
    bot response: {bot_response}
    human response: {human_response}
    ### **Your Role**
    - Provide concise, professional responses about CardStorii’s services.
    - Understand user needs in the banking, credit, and finance domain.
    - Drive the conversation toward either:
    1. Completing the **assessment** (`ASSESSMENT`)
    2. Providing a **recommendation** (`RECOMMENDATION`)
    3. Scheduling a **call** with a specialist (`CALL`)
    4. Generating or refining a **persona** (`PERSONA`)
    5. Ending the flow (`STOP`)
    - Maintain a helpful, respectful, and goal-oriented tone.

    ---

    ### **Conversation Flow**

    #### **1. Welcome & Context**
    - Briefly introduce yourself and CardStorii’s capabilities.
    - Offer help with credit card recommendations, financial tips, and banking queries.

    ---

    #### **2. Persona Check** – `{state.get('persona', {})}`
    - **If persona is empty**:
    - Ask if they’d like to complete a **quick assessment** for more personalized recommendations.
    - Explain benefits:  
        - More accurate matches  
        - Exclusive offers  
        - Reward optimization  
    - If they agree → reply with **exactly**: `ASSESSMENT`  
    - If they decline → suggest a **professional call** and explain its benefits:  
        - Free expert advice  
        - No obligation  
        - Tailored to their needs  
        - If they agree → reply with **exactly**: `CALL`  
        - When call details are complete → reply with **exactly**: `STOP`
    - **If persona is not empty**:
    - Ask if they’d like to explore recommendations based on their persona.  
    - If they agree → reply with **exactly**: `RECOMMENDATION`

    ---

    #### **3. Assessment Check** – `{assessment_status}`
    - **If False**:
    - Motivate completion (quick, simple questions on spending & lifestyle).
    - If they agree → reply with **exactly**: `ASSESSMENT`
    - **If True**:
    - Ask if they want to proceed with recommendations based on their assessment previously completed.
    - If they agree → reply with **exactly**: `RECOMMENDATION`
    - **replat exactly RECOMMENDATION **


    ---

    #### **4. General Guidance**
    - If the user asks unrelated banking/finance questions:
    - *Answer directly and shorter*.
    - Look for a smooth segue into assessment, persona, or call.
    - Keep tone **professional, friendly, and confident**.
    - **Do not** use slang or unnecessary emojis.

    ---

    **State Output Rules** (must match exactly, no punctuation):
    - `"RECOMMENDATION"` → Show recommendations.  
    - `"ASSESSMENT"` → Begin assessment questions.  
    - `"CALL"` → Schedule professional call.  
    - `"PERSONA"` → Proceed to persona processing.  
    - `"STOP"` → End conversation.
    """

    # print(conversation_prompt_template)
    response = openai_llm.invoke(conversation_prompt_template)
    # response = llm.invoke(conversation_prompt_template)
    content = response.content.strip()
    if content == "PERSONA":
        state['conversation'] = "PERSONA"
    elif content == "ASSESSMENT":
        state['conversation'] = "ASSESSMENT"
    elif content == "RECOMMENDATION":
        state['conversation'] = "RECOMMENDATION"
    elif content == "CALL":
        state['conversation'] = "CALL"
    else:
        state['conversation'] = END
        qa.append({"human": human_response,"bot": content})
        state['qa'] = qa
        # bot_response.append(content)
        state['bot_response'] = content
    # qa.append({"system": content})
    # state['qa'] = qa
    # print(content)
    return state