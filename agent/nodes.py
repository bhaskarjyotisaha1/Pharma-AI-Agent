
import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate

from agent.state import PharmaAgentState


# ============================================================
# DATABASE CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

DB_PATH = BASE_DIR / "pharma_ai_agent.db"


def get_db_connection():

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# ============================================================
# GROQ AI CONFIGURATION
# ============================================================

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


# ============================================================
# NODE 1: QUERY ANALYSIS
# ============================================================

def query_analysis_node(state: PharmaAgentState):

    user_query = state["user_query"].lower()

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT condition_id, condition_name
            FROM medical_conditions
        """)

        conditions = cursor.fetchall()

    finally:
        connection.close()

    condition_aliases = {
        "diabetes": "Type 2 diabetes",
        "type 2 diabetes mellitus": "Type 2 diabetes",
        "type ii diabetes": "Type 2 diabetes",
        "high blood pressure": "Hypertension",
        "high bp": "Hypertension",
        "heart attack": "Coronary artery disease",
        "gerd": "Gastroesophageal reflux disease (GERD)",
        "eczema": "Atopic dermatitis (eczema)"
    }

    matched_condition = None

    # Match exact database condition names.
    # Longer names are checked first.

    for condition in sorted(
        conditions,
        key=lambda x: len(x["condition_name"]),
        reverse=True
    ):

        if condition["condition_name"].lower() in user_query:
            matched_condition = condition["condition_name"]
            break

    # Match alternative condition names.

    if not matched_condition:

        for alias, actual_condition in condition_aliases.items():

            if alias in user_query:
                matched_condition = actual_condition
                break

    # --------------------------------------------------------
    # INTENT CLASSIFICATION
    # --------------------------------------------------------

    broad_condition_phrases = [
        "complete educational information",
        "complete information about",
        "comprehensive information about",
        "complete overview of",
        "comprehensive overview of",
        "detailed information about",
        "full information about",
        "overall information about",
        "all information about",
        "everything about",
        "all aspects of",
        "in detail about"
    ]

    is_broad_condition_question = (
        matched_condition is not None
        and any(
            phrase in user_query
            for phrase in broad_condition_phrases
        )
    )

    if is_broad_condition_question:

        query_intent = "condition_details"

    # --------------------------------------------------------
    # MEDICINE SAFETY
    # --------------------------------------------------------

    elif any(word in user_query for word in [
        "side effect",
        "side effects",
        "medicine safety",
        "drug safety",
        "contraindication",
        "safety information"
    ]):

        query_intent = "medicine_safety"

    # --------------------------------------------------------
    # COMPLICATIONS
    # --------------------------------------------------------

    elif any(word in user_query for word in [
        "complication",
        "complications"
    ]):

        query_intent = "complications"

    # --------------------------------------------------------
    # EMERGENCIES
    # --------------------------------------------------------

    elif any(word in user_query for word in [
        "emergency",
        "emergencies",
        "urgent warning",
        "emergency signs",
        "warning signs"
    ]):

        query_intent = "emergencies"

    # --------------------------------------------------------
    # SOURCES
    # --------------------------------------------------------

    elif any(word in user_query for word in [
        "source",
        "sources",
        "reference",
        "references",
        "publisher"
    ]):

        query_intent = "sources"

    # --------------------------------------------------------
    # MEDICINES
    # --------------------------------------------------------

    elif any(word in user_query for word in [
        "medicine",
        "medicines",
        "medication",
        "medications",
        "drug",
        "drugs",
        "medicine class",
        "medicine classes",
        "pharmaceutical class"
    ]):

        query_intent = "medicines"

    # --------------------------------------------------------
    # CONDITIONS
    # --------------------------------------------------------

    elif any(word in user_query for word in [
        "condition",
        "conditions",
        "disease",
        "diseases"
    ]):

        query_intent = "conditions"

    # --------------------------------------------------------
    # DATASET OVERVIEW
    # --------------------------------------------------------

    elif any(word in user_query for word in [
        "dataset",
        "database",
        "tables",
        "records",
        "what data",
        "available information"
    ]):

        query_intent = "dataset_overview"

    # --------------------------------------------------------
    # GENERAL CONDITION QUESTIONS
    # --------------------------------------------------------

    elif matched_condition:

        query_intent = "condition_details"

    else:

        query_intent = "unknown"

    return {
        "condition_name": matched_condition,
        "query_intent": query_intent,
        "information_found": (
            matched_condition is not None
            or query_intent != "unknown"
        )
    }


# ============================================================
# NODE 2: CONDITION INFORMATION
# ============================================================

def condition_analysis_node(state: PharmaAgentState):

    condition_name = state.get("condition_name")

    if not condition_name:

        return {
            "condition_information": None
        }

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM medical_conditions
            WHERE condition_name = ?
        """, (condition_name,))

        result = cursor.fetchone()

    finally:
        connection.close()

    condition_information = (
        dict(result) if result else None
    )

    return {
        "condition_information": condition_information,
        "information_found": condition_information is not None
    }


# ============================================================
# NODE 3: COMPLICATIONS AND MEDICINES
# ============================================================

def pharmaceutical_information_node(state: PharmaAgentState):

    condition_name = state.get("condition_name")

    if not condition_name:

        return {
            "complications": [],
            "medicines": []
        }

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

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

    finally:
        connection.close()

    return {
        "complications": complications,
        "medicines": medicines
    }


# ============================================================
# NODE 4: SAFETY AND EMERGENCY INFORMATION
# ============================================================

def safety_analysis_node(state: PharmaAgentState):

    medicines = state.get("medicines") or []

    connection = get_db_connection()

    try:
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

        cursor.execute("""
            SELECT *
            FROM medical_emergencies
        """)

        emergency_information = [
            dict(row) for row in cursor.fetchall()
        ]

    finally:
        connection.close()

    # Basic emergency phrase detection.
    # This is NOT a complete emergency screening system.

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


# ============================================================
# NODE 5: DATABASE-WIDE INFORMATION RETRIEVAL
# ============================================================

def database_retrieval_node(state: PharmaAgentState):

    intent = state.get("query_intent")
    condition_name = state.get("condition_name")

    database_context = {}

    connection = get_db_connection()

    try:
        cursor = connection.cursor()

        # ----------------------------------------------------
        # 1. MEDICAL CONDITIONS
        # ----------------------------------------------------

        if intent == "conditions":

            cursor.execute("""
                SELECT *
                FROM medical_conditions
                ORDER BY condition_id
            """)

            database_context["medical_conditions"] = [
                dict(row) for row in cursor.fetchall()
            ]

        # ----------------------------------------------------
        # 2. MEDICINES AND CONDITION MEDICINE MAPPINGS
        # ----------------------------------------------------

        elif intent == "medicines":

            if condition_name:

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

                database_context["condition_medicines"] = [
                    dict(row) for row in cursor.fetchall()
                ]

            else:

                cursor.execute("""
                    SELECT *
                    FROM medicines
                    ORDER BY medicine_class_id
                """)

                database_context["medicines"] = [
                    dict(row) for row in cursor.fetchall()
                ]

        # ----------------------------------------------------
        # 3. MEDICAL COMPLICATIONS
        # ----------------------------------------------------

        elif intent == "complications":

            if condition_name:

                cursor.execute("""
                    SELECT *
                    FROM medical_complications
                    WHERE condition_name = ?
                """, (condition_name,))

            else:

                cursor.execute("""
                    SELECT *
                    FROM medical_complications
                """)

            database_context["medical_complications"] = [
                dict(row) for row in cursor.fetchall()
            ]

        # ----------------------------------------------------
        # 4. MEDICINE SAFETY
        # ----------------------------------------------------

        elif intent == "medicine_safety":

            if condition_name:

                cursor.execute("""
                    SELECT DISTINCT ms.*
                    FROM medicine_safety ms
                    JOIN condition_medicines cm
                        ON ms.medicine_class_id = cm.medicine_class_id
                    JOIN medical_conditions c
                        ON cm.condition_id = c.condition_id
                    WHERE c.condition_name = ?
                """, (condition_name,))

            else:

                cursor.execute("""
                    SELECT *
                    FROM medicine_safety
                """)

            database_context["medicine_safety"] = [
                dict(row) for row in cursor.fetchall()
            ]

        # ----------------------------------------------------
        # 5. MEDICAL EMERGENCIES
        # ----------------------------------------------------

        elif intent == "emergencies":

            cursor.execute("""
                SELECT *
                FROM medical_emergencies
            """)

            database_context["medical_emergencies"] = [
                dict(row) for row in cursor.fetchall()
            ]

        # ----------------------------------------------------
        # 6. MEDICAL SOURCES
        # ----------------------------------------------------

        elif intent == "sources":

            cursor.execute("""
                SELECT *
                FROM medical_sources
            """)

            database_context["medical_sources"] = [
                dict(row) for row in cursor.fetchall()
            ]

        # ----------------------------------------------------
        # 7. DATASET OVERVIEW
        # ----------------------------------------------------

        elif intent == "dataset_overview":

            tables = [
                "medical_conditions",
                "medical_complications",
                "medicines",
                "condition_medicines",
                "medicine_safety",
                "medical_emergencies",
                "medical_sources"
            ]

            database_context["dataset_summary"] = {}

            for table in tables:

                cursor.execute(
                    f"SELECT COUNT(*) AS total FROM {table}"
                )

                database_context["dataset_summary"][table] = (
                    cursor.fetchone()["total"]
                )

        # ----------------------------------------------------
        # 8. CONDITION-SPECIFIC INFORMATION
        # ----------------------------------------------------

        elif intent == "condition_details" and condition_name:

            cursor.execute("""
                SELECT *
                FROM medical_conditions
                WHERE condition_name = ?
            """, (condition_name,))

            row = cursor.fetchone()

            if row:

                database_context["medical_conditions"] = dict(row)

            cursor.execute("""
                SELECT *
                FROM medical_complications
                WHERE condition_name = ?
            """, (condition_name,))

            database_context["medical_complications"] = [
                dict(row) for row in cursor.fetchall()
            ]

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

            database_context["condition_medicines"] = [
                dict(row) for row in cursor.fetchall()
            ]

            cursor.execute("""
                SELECT DISTINCT ms.*
                FROM medicine_safety ms
                JOIN condition_medicines cm
                    ON ms.medicine_class_id = cm.medicine_class_id
                JOIN medical_conditions c
                    ON cm.condition_id = c.condition_id
                WHERE c.condition_name = ?
            """, (condition_name,))

            database_context["medicine_safety"] = [
                dict(row) for row in cursor.fetchall()
            ]

        return {
            "database_context": database_context,
            "information_found": (
                state.get("information_found", False)
                or any(
                    bool(value)
                    for value in database_context.values()
                )
            )
        }

    finally:
        connection.close()


# ============================================================
# NODE 6: GROQ AI RESPONSE GENERATION
# ============================================================

def generate_response_node(state: PharmaAgentState):

    if state.get("emergency_detected"):

        return {
            "final_response": (
                "Your message mentions a possible emergency warning sign. "
                "Please contact local emergency services immediately "
                "or go to the nearest emergency department. "
                "Do not delay urgent care while using this AI assistant."
            )
        }

    database_context = state.get("database_context") or {}
    user_query = state.get("user_query", "").lower()
    query_intent = state.get("query_intent")

    if not database_context:

        return {
            "final_response": (
                "I could not find relevant information for your question "
                "in the current pharmaceutical dataset. Please try asking "
                "about a condition, medicine, complication, safety topic, "
                "medical emergency, or available reference source."
            )
        }

    # --------------------------------------------------------
    # DIRECT DATABASE FORMATTING:
    # ALL MEDICINE SAFETY RECORDS
    # --------------------------------------------------------

    if query_intent == "medicine_safety" and any(
        word in user_query
        for word in ["all", "list", "every", "complete", "show"]
    ):

        connection = get_db_connection()

        try:
            cursor = connection.cursor()

            cursor.execute("""
                SELECT
                    safety_id,
                    medicine_class,
                    safety_topic,
                    summary,
                    urgent_action_note
                FROM medicine_safety
                ORDER BY safety_id
            """)

            records = cursor.fetchall()

        finally:
            connection.close()

        if not records:
            return {
                "final_response": "No medicine safety records were found."
            }

        response_lines = [
            "## Medicine Safety Information — All Records",
            "",
            f"Total records: {len(records)}",
            "",
            "| Safety ID | Medicine Class | Safety Topic | Summary | Urgent Action Note |",
            "|---|---|---|---|---|"
        ]

        for record in records:

            safety_id = str(
                record["safety_id"] or ""
            ).replace("|", "\\|")

            medicine_class = str(
                record["medicine_class"] or ""
            ).replace("|", "\\|")

            safety_topic = str(
                record["safety_topic"] or ""
            ).replace("|", "\\|")

            summary = str(
                record["summary"] or ""
            ).replace("|", "\\|")

            urgent_note = str(
                record["urgent_action_note"] or ""
            ).replace("|", "\\|")

            response_lines.append(
                f"| {safety_id} | {medicine_class} | "
                f"{safety_topic} | {summary} | {urgent_note} |"
            )

        response_lines.extend([
            "",
            "**Educational note:** This is an educational starter dataset, "
            "not a complete clinical reference or a substitute for "
            "professional medical advice."
        ])

        return {
            "final_response": "\n".join(response_lines)
        }

    # --------------------------------------------------------
    # DIRECT DATABASE FORMATTING:
    # ALL MEDICAL COMPLICATION RECORDS
    # --------------------------------------------------------

    if query_intent == "complications" and any(
        word in user_query
        for word in ["all", "list", "every", "complete", "show"]
    ):

        records = database_context.get(
            "medical_complications", []
        )

        if not records:
            return {
                "final_response": (
                    "No medical complication records were found."
                )
            }

        response_lines = [
            "## Medical Complications — Database Records",
            "",
            f"Total records: {len(records)}",
            "",
            "| Complication ID | Condition | Complication | Organ System | Relationship Note | Severity Context |",
            "|---|---|---|---|---|---|"
        ]

        for record in records:

            complication_id = str(
                record.get("complication_id") or ""
            ).replace("|", "\\|")

            condition = str(
                record.get("condition_name") or ""
            ).replace("|", "\\|")

            complication = str(
                record.get("complication_name") or ""
            ).replace("|", "\\|")

            organ_system = str(
                record.get("organ_system") or ""
            ).replace("|", "\\|")

            relationship_note = str(
                record.get("relationship_note") or ""
            ).replace("|", "\\|").replace("\n", " ")

            severity_context = str(
                record.get("severity_context") or ""
            ).replace("|", "\\|").replace("\n", " ")

            response_lines.append(
                f"| {complication_id} | {condition} | "
                f"{complication} | {organ_system} | "
                f"{relationship_note} | {severity_context} |"
            )

        response_lines.extend([
            "",
            "**Educational note:** These are records from an educational "
            "starter dataset. They require clinical review and are not "
            "a substitute for professional medical advice."
        ])

        return {
            "final_response": "\n".join(response_lines)
        }

    # --------------------------------------------------------
    # NORMAL GROQ AI RESPONSE
    # --------------------------------------------------------

    llm = get_llm()

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            """
            You are a pharmaceutical educational information assistant.

            DATABASE RULES:

            1. Use the supplied database context as your factual source.
            2. Use all relevant records provided for the user's question.
            3. Do not invent medical facts, treatments, medicines,
               complications, references, URLs or database records.
            4. If requested information is missing, clearly say so.
            5. Do not claim that the dataset contains information
               that was not retrieved.
            6. Preserve the names and important details of database records.
            7. Explain database table counts when asked about the dataset.
            8. Do not claim that a record is clinically verified unless
               its evidence_status explicitly supports that claim.
            9. Do not claim to have independently checked external sources.
            10. Never diagnose an individual.
            11. Never prescribe medicines or provide patient-specific doses.
            12. Recommend consulting a qualified healthcare professional
                when appropriate.

            RESPONSE STYLE:

            A. DEFINITION QUESTIONS:
            Give a simple definition in approximately 40-60 words.

            B. SPECIFIC QUESTIONS:
            Answer only the requested topic.

            C. GENERAL QUESTIONS:
            Give a clear explanation using relevant database information.

            D. DETAILED CONDITION QUESTIONS:
            When the intent is condition_details, organize the answer
            into relevant sections:

            1. Condition overview and description.
            2. Common symptoms.
            3. Risk factors.
            4. Documented complications.
            5. Associated medicine classes.
            6. Medicine safety information.
            7. Important educational limitations.

            Use the actual retrieved database records for these sections.
            Include all relevant retrieved records.
            If a section has no retrieved information, say that the
            current dataset does not provide it.
            Do not invent missing information.

            E. LIST QUESTIONS:
            List the requested records accurately.
            Do not invent missing entries.

            F. DATASET QUESTIONS:
            Explain the available tables and their record counts.
            Distinguish a table summary from actual table contents.

            G. MEDICINE TABLE QUESTIONS:
            When actual medicine records are provided, list their
            medicine class, therapeutic area, general use and other
            requested fields. Do not replace actual records with
            a table count or claim the records are unavailable.

            Always match the response length to the user's question.

            IMPORTANT:
            This is an educational starter dataset, not a complete
            clinical reference or a substitute for professional care.
            """
        ),
        (
            "human",
            """
            User question:
            {user_query}

            Detected question intent:
            {query_intent}

            Matched condition:
            {condition_name}

            Retrieved database information:
            {database_context}

            Answer the user's actual question using the retrieved records.
            """
        )
    ])

    chain = prompt | llm

    response = chain.invoke({
        "user_query": state["user_query"],
        "query_intent": state.get("query_intent"),
        "condition_name": state.get("condition_name"),
        "database_context": database_context
    })

    return {
        "final_response": response.content
    }
