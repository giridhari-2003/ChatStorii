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
from typing import Any
import re
import ast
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




def aggregate(state: State) -> State:
    # prompt = f"""
    # You have collected the following Q&A: {state['qa']}
    # Create a Python dictionary where keys are exactly these categories: 
    # airways, road, movies, dining, fashion, fitness_healthcare, shopping, railways, insurance_investment
    # and values are ratings from 1-5 based on the user's lifestyle.
    # If a category was never mentioned in the Q&A, set its value to 0.
    # The dictionary must contain only these keys and their corresponding ratings.
    #     """
    prompt = f"""
                Given the following Q&A: {state.get("assesment_qna", [])},
                return a Python dictionary with exactly these keys (in this order):
                Air Travel, Shopping, Entertainment, Road Travel, Fashion, Dining,
                InsuranceInvestment, FitnessHealthcare, Rail Travel.

                Each value must be an integer rating from 1 to 5, based on the user's lifestyle.
                If a category is not mentioned in the Q&A, assign it a value of 0.

                Output only the dictionary with these keys and their ratings.
            """

    response = llm.invoke(prompt)
    state["final_json"] = response.content
    print("Final JSON:", state["final_json"])
    return state

def clean_persona(state: State) -> State:
    """    Cleans the persona by removing any unnecessary characters or formatting.
    """
    content = state.get("final_json")
    # content = state["final_json"]
    # clean_str = re.sub(r"```(?:python)?\s*", "", content)
    clean_str = re.sub(r"```(?:python|json)?\s*", "", content, flags=re.IGNORECASE)

    clean_str = clean_str.replace("```", "").strip()
    persona = ast.literal_eval(clean_str)
    state["persona"] = persona
    return state

def top_3_persona(state: State) -> State:
    """    Extracts the top 3 categories from the persona based on their ratings.
    """
    data = state.get("persona")
    sorted_items = sorted(data.items(), key=lambda x: x[1], reverse=True)
    fourth_value = sorted_items[3][1]
    filtered_items = [(k, v) for k, v in sorted_items if v >= fourth_value]
    category_order ={
            "Air Travel": 1,
            "Shopping": 2,
            "Entertainment": 3,
            "Road Travel": 4,
            "Fashion": 5,
            "Dining" : 6,
            "InsuranceInvestment" : 7,
            "FitnessHealthcare" : 8,
            "Rail Travel": 9              
    }
    filtered_items_sorted = sorted(
        filtered_items,
        key=lambda x: (-x[1], category_order[x[0]])
    )

    # Step 4: keep top 3
    top_3 = filtered_items_sorted[:3]
    top_3_list = [v for  v,_ in top_3]
    
    state["top_3_list"] = top_3_list
    print("Top 3 Categories:", top_3_list)
    return state

def card_recomendation(state:State) -> str:
    conn = psycopg2.connect(
    dbname="VoiceBot",
    user="postgres",
    password="byteiq1234",
    host="localhost",
    port="5432"
        )    
    qa = state.get('qa', [])
    human_response = state.get('human_response', "")
    top_3_list = state.get("top_3_list", [])
    source_id_query = """
            WITH scored AS (
                SELECT 
                    source_id,
                    primary_category,
                    secondary_category,
                    tertiary_category,
                    CASE
                        WHEN primary_category   = %(primary)s
                        AND secondary_category = %(secondary)s
                        AND tertiary_category  = %(tertiary)s THEN 100

                        WHEN primary_category   = %(primary)s
                        AND secondary_category = %(secondary)s THEN 90

                        WHEN primary_category   = %(primary)s
                        AND tertiary_category  = %(tertiary)s THEN 80

                        WHEN secondary_category = %(secondary)s
                        AND tertiary_category  = %(tertiary)s THEN 70

                        WHEN primary_category   = %(primary)s THEN 75
                        WHEN secondary_category = %(secondary)s THEN 60
                        WHEN tertiary_category  = %(tertiary)s THEN 50
                        ELSE 0
                    END AS score
                FROM "cs_platform_products_cardstorii_category"
            ),
            ranked AS (
                SELECT *,
                    DENSE_RANK() OVER (ORDER BY score DESC) AS rnk
                FROM scored
            )
            SELECT source_id, score
            FROM ranked
            WHERE rnk <= (
                SELECT rnk
                FROM ranked
                ORDER BY score DESC
                LIMIT 1 OFFSET 4
            )
            ORDER BY score DESC;
            """

    params = {
        "primary":   top_3_list[0],
        "secondary": top_3_list[1],
        "tertiary":  top_3_list[2]
    }
    cur = conn.cursor()
    cur.execute(source_id_query, params)
    rows = cur.fetchall()
    source_id_rows = [v for  v,_ in rows]

    placeholders = ','.join(['%s'] * len(source_id_rows))

    query = f"""
        SELECT 
            source_id,
            transparency_score,
            image_url
        FROM 
            cs_platform_products
        WHERE 
            source_id IN ({placeholders})
        ORDER BY 
            transparency_score DESC
        LIMIT 5
    """

    cur.execute(query, source_id_rows)
    top_cards = cur.fetchall()
    cur.close()
    conn.close()

    state["top_cards"] = top_cards
    state["bot_response"] = top_cards

    qa.append({"human": human_response, "bot": f"Top Cards: {top_cards}"})
    state['qa'] = qa
    # print("Top Cards:", top_cards)
    return state
