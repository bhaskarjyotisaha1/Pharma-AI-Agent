
import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate

from agent.state import PharmaAgentState


# Load environment variables
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DB_PATH = BASE_DIR / "pharma_ai_agent.db"


# Database connection
def get_db_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


# Initialize Groq LLM
def get_llm():
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError("GROQ_API_KEY is missing from .env file.")

    model_name = os.getenv(
        "GROQ_MODEL",
        "openai/gpt-oss-20b"
    )

    return ChatGroq(
        model=model_name,
        temperature=0.1,
        api_key=api_key
    )


# NODE 1: Analyze user query
def query_analysis_node(state: PharmaAgentState):

    user_query = state["user_query"].lower()

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT condition_id, condition_name
        FROM medical_conditions
    """)

    conditions = cursor.fetchall()
    connection.close()

    matched_condition = None

    # Find the longest matching condition name
    for condition in sorted(
        conditions,
        key=lambda x: len(x["condition_name"]),
        reverse=True
    ):

        if condition["condition_name"].lower() in user_query:
            matched_condition = condition["condition_name"]
            break

    return {
        "condition_name": matched_condition,
        "information_found": matched_condition is not None
    }


# NODE 2: Retrieve condition information
def condition_analysis_node(state: PharmaAgentState):

    condition_name = state.get("condition_name")

    if not condition_name:
        return {
            "condition_information": None
        }

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM medical_conditions
        WHERE condition_name = ?
    """, (condition_name,))

    result = cursor.fetchone()
    connection.close()

    condition_information = dict(result) if result else None

    return {
        "condition_information": condition_information,
        "information_found": condition_information is not None
    }


# NODE 3: Retrieve complications and medicine information
def pharmaceutical_information_node(state: PharmaAgentState):

    condition_name = state.get("condition_name")

    if not condition_name:
        return {
            "complications": [],
            "medicines": []
        }

    connection = get_db_connection()
    cursor = connection.cursor()

    # Retrieve complications
    cursor.execute("""
        SELECT *
        FROM medical_complications
        WHERE condition_id = (
            SELECT condition_id
            FROM medical_conditions
            WHERE condition_name = ?
        )
    """, (condition_name,))

    complications = [
        dict(row) for row in cursor.fetchall()
    ]

    # Retrieve associated medicine classes
    cursor.execute("""
        SELECT
            m.*,
            cm.clinical_context_note,
            cm.recommendation_status,
            cm.source_review_required
        FROM condition_medicines cm
        JOIN medicines m
            ON cm.medicine_class_id = m.medicine_class_id
        JOIN medical_conditions c
            ON cm.condition_id = c.condition_id
        WHERE c.condition_name = ?
    """, (condition_name,))

    medicines = [
        dict(row) for row in cursor.fetchall()
    ]

    connection.close()

    return {
        "complications": complications,
        "medicines": medicines
    }


# NODE 4: Retrieve safety and emergency information
def safety_analysis_node(state: PharmaAgentState):

    medicines = state.get("medicines") or []

    connection = get_db_connection()
    cursor = connection.cursor()

    safety_information = []

    for medicine in medicines:

        cursor.execute("""
            SELECT *
            FROM medicine_safety
            WHERE medicine_class_id = ?
        """, (medicine["medicine_class_id"],))

        safety_information.extend(
            dict(row) for row in cursor.fetchall()
        )

    # Retrieve emergency warning information
    cursor.execute("""
        SELECT *
        FROM medical_emergencies
    """)

    emergency_information = [
        dict(row) for row in cursor.fetchall()
    ]

    connection.close()

    # Basic emergency phrase detection.
    # This is a safety trigger, not a diagnostic system.
    emergency_phrases = [
        "chest pain",
        "difficulty breathing",
        "can't breathe",
        "cannot breathe",
        "unconscious",
        "not responding",
        "severe bleeding",
        "face drooping",
        "sudden weakness",
        "seizure",
        "suicidal",
        "want to kill myself"
    ]

    user_query = state["user_query"].lower()

    emergency_detected = any(
        phrase in user_query
        for phrase in emergency_phrases
    )

    return {
        "safety_information": safety_information,
        "emergency_information": emergency_information,
        "emergency_detected": emergency_detected
    }


# NODE 5: Generate final educational response
def generate_response_node(state: PharmaAgentState):

    # Emergency response takes priority over normal generation
    if state.get("emergency_detected"):

        return {
            "final_response": (
                "Your message mentions a possible emergency warning sign. "
                "Please contact local emergency services immediately or "
                "go to the nearest emergency department. Do not delay "
                "urgent care while using this AI assistant."
            )
        }

    # Do not invent information for unsupported conditions
    if not state.get("information_found"):

        return {
            "final_response": (
                "I could not identify this condition in the current "
                "medical database. I cannot reliably provide condition-"
                "specific information from the available records. "
                "Please consult a qualified healthcare professional."
            )
        }

    llm = get_llm()

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            """
            You are a pharmaceutical educational information assistant.

            Follow these rules strictly:

            1. Use only the medical information provided in the context.
            2. Do not invent medical facts, treatments or complications.
            3. Explain the identified condition in understandable language.
            4. Explain documented complications.
            5. Explain medicine classes and their general educational uses.
            6. Explain relevant medicine safety information.
            7. Never prescribe a medicine to an individual.
            8. Never provide patient-specific medicine doses.
            9. Do not claim that a medicine class is suitable for every patient.
            10. Clearly identify missing or unverified evidence.
            11. Recommend consultation with a qualified healthcare professional.
            12. Include urgent warning information when relevant.
            13. Do not present this response as a medical diagnosis.

            If information is missing, say that it is not available
            in the supplied database context.
            """
        ),
        (
            "human",
            """
            User question:
            {user_query}

            Condition information:
            {condition_information}

            Documented complications:
            {complications}

            Medicine information:
            {medicines}

            Medicine safety information:
            {safety_information}

            Emergency warning information:
            {emergency_information}

            Prepare a clear, structured educational response.
            """
        )
    ])

    chain = prompt | llm

    response = chain.invoke({
        "user_query": state["user_query"],
        "condition_information": state.get("condition_information"),
        "complications": state.get("complications"),
        "medicines": state.get("medicines"),
        "safety_information": state.get("safety_information"),
        "emergency_information": state.get("emergency_information")
    })

    return {
        "final_response": response.content
    }
