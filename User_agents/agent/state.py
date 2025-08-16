
from typing_extensions import TypedDict
from typing import Any
from typing import List, Dict

class State(TypedDict, total=False):
    conversation: str
    bot_response: list
    human_response: list
    qa: list
    assesment_qna : List[Dict[str, Any]]
    current_question: str
    assesment: str
    final_json: str
    persona: dict
    top_3_list : List[str]
    top_cards: List[Dict[str, Any]]
    assessment_status : bool