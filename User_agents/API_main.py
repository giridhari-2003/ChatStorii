import uvicorn
from fastapi import FastAPI, Depends
from pydantic import BaseModel
from typing import List, Optional, Dict, Any

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

# ---- Import your existing modules ----
import time
from typing import TypedDict, Annotated, List
from langgraph.graph import StateGraph
from langgraph.graph import START, END
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from agent.state import State
from agent.conversation import conversation
from agent.assesment import generate_question
from agent.recommendation import aggregate,card_recomendation, clean_persona, top_3_persona
from agent.scheduler import call_schudler
from agent.post_assesment import post_conversation
from langchain_google_genai import ChatGoogleGenerativeAI
from typing import List, Dict
from langgraph.checkpoint.memory import MemorySaver
from typing_extensions import TypedDict
from typing import Any
import re
import ast
import psycopg2
from langchain_openai import ChatOpenAI

# ---- LangGraph memory ----
memory = MemorySaver()

# ---- Pydantic Schemas ----
class ChatRequest(BaseModel):
    user_id: str
    message: str

class ChatResponse(BaseModel):
    user_id: str
    bot_response: Optional[str] = None
    state: Optional[Dict[str, Any]] = None


# ---- Build Workflow ----
def build_app() -> State:
    workflow = StateGraph(State)
    workflow.add_node("conversation", conversation)
    workflow.add_node("generate_question", generate_question)
    workflow.add_node("post_assessment", post_conversation)
    workflow.add_node("aggregate", aggregate)
    workflow.add_node("clean_persona", clean_persona)
    workflow.add_node("top_3_persona", top_3_persona)
    workflow.add_node("card_recommendation", card_recomendation)  # fix spelling
    workflow.add_node("call_scheduler", call_schudler) 

    def decide_next(state: State):
        if state.get("conversation") == "RECOMMENDATION":
            return "aggregate"
        elif state.get("conversation") == "ASSESSMENT":
            return "generate_question"
        elif state.get("conversation") == "CALL":
            return "call_scheduler"
        elif state.get("conversation") == "PERSONA":
            return "top_3_persona"
        elif state.get("conversation") == "STOP":
            return END
        elif state.get("conversation") == "POST_ASSESSMENT":
            return "post_assessment"
        else:
            return END

    workflow.add_edge(START, "conversation")
    workflow.add_conditional_edges(
        "conversation",decide_next,{"generate_question": "generate_question",
                                    "card_recommendation": "card_recommendation",
                                    "call_scheduler": "call_scheduler",
                                    "top_3_persona": "top_3_persona",
                                    "aggregate": "aggregate",
                                    "post_assessment": "post_assessment",
                                    END: END})
    def decide_next_from_assesment(state: State):
        # print(state["assesment"])
        # print("conversation" if state["assesment"] == "Completed" else "END")
        return "post_assessment" if state["assesment"] == "Completed" else END

    workflow.add_conditional_edges(
        "generate_question",
        decide_next_from_assesment,
        { "post_assessment": "post_assessment", END: END}
    )
    # workflow.add_edge("generate_question", "conversation")
    def decide_next_from_post_assessment(state: State):
        if state.get("conversation") == "RECOMMENDATION":
            return "aggregate"
        elif state.get("conversation") == "CONVERSATION":
            return "conversation"
        else :
            return END
    workflow.add_conditional_edges(
        "post_assessment",
        decide_next_from_post_assessment,
        { "aggregate": "aggregate","conversation" : "conversation",  END: END}
    )
    workflow.add_edge("aggregate", "clean_persona")
    workflow.add_edge("clean_persona", "top_3_persona")
    workflow.add_edge("top_3_persona", "card_recommendation")
    workflow.add_edge("card_recommendation", "call_scheduler")
    workflow.add_edge("call_scheduler", END)
    
    return workflow.compile(checkpointer=memory)


# ---- Initialize workflow once ----
graph_app = build_app()


# ---- FastAPI app ----
app = FastAPI(title="LLM Chatbot API")


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    config = {"configurable": {"thread_id": request.user_id}, "recursion_limit": 500}

    # run chatbot
    state: State = graph_app.invoke({"human_response": request.message}, config=config)

    # get bot response
    bot_responses = state.get("bot_response", [])
    last_bot = bot_responses[-1] if bot_responses else None

    return ChatResponse(
        user_id=request.user_id,
        bot_response=bot_responses,
        state=dict(state)  # return state if you want debugging/frontend state tracking
    )


@app.get("/")
def root():
    return {"message": "LLM Chatbot API is running"}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
