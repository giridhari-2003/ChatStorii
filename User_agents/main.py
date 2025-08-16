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

memory = MemorySaver()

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
def run_chat():
    app = build_app()
    config = {"configurable": {"thread_id": "session1"}, "recursion_limit": 500}

    print("Chat started (type 'quit' to exit)\n")
    while True:
        message = input("You: ")
        if message.lower() in {"quit", "exit"}:
            print("Exiting chat.")
            break
        # feed into workflow
        state: State = app.invoke({"human_response": message}, config=config)
        
        # show bot's latest response if present
        bot_responses = state.get("bot_response", [])
        if bot_responses:
            print("Bot:", bot_responses)

if __name__ == "__main__":
    run_chat()