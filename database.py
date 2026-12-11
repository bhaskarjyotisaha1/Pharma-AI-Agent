
import csv
import sqlite3
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parent
DATASET_DIR = BASE_DIR / "datasets"
DB_PATH = BASE_DIR / "pharma_ai_agent.db"


def connect_db():
    """Connect to the SQLite database."""
    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_tables():
    """Create all database tables."""

    connection = connect_db()
    cursor = connection.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS medical_conditions (
            condition_id TEXT PRIMARY KEY,
            condition_name TEXT,
            category TEXT,
            description TEXT,
            common_symptoms TEXT,
            risk_factors TEXT,
            documented_complications TEXT,
            urgent_warning_signs TEXT,
            reference_url TEXT,
            evidence_status TEXT,
            last_reviewed TEXT,
            notes TEXT
        );

        CREATE TABLE IF NOT EXISTS medical_complications (
            complication_id TEXT PRIMARY KEY,
            condition_id TEXT,
            condition_name TEXT,
            complication_name TEXT,
            organ_system TEXT,
            relationship_note TEXT,
            severity_context TEXT,
            reference_url TEXT,
            evidence_status TEXT,
            FOREIGN KEY (condition_id)
                REFERENCES medical_conditions(condition_id)
        );

        CREATE TABLE IF NOT EXISTS medicines (
            medicine_class_id TEXT PRIMARY KEY,
            medicine_class TEXT,
            therapeutic_area TEXT,
            general_use TEXT,
            generic_examples TEXT,
            important_safety_summary TEXT,
            official_label_search_url TEXT,
            evidence_status TEXT,
            notes TEXT
        );

        CREATE TABLE IF NOT EXISTS condition_medicines (
            mapping_id TEXT PRIMARY KEY,
            condition_id TEXT,
            medicine_class_id TEXT,
            clinical_context_note TEXT,
            recommendation_status TEXT,
            source_review_required TEXT,
            FOREIGN KEY (condition_id)
                REFERENCES medical_conditions(condition_id),
            FOREIGN KEY (medicine_class_id)
                REFERENCES medicines(medicine_class_id)
        );

        CREATE TABLE IF NOT EXISTS medicine_safety (
            safety_id TEXT PRIMARY KEY,
            medicine_class_id TEXT,
            medicine_class TEXT,
            safety_topic TEXT,
            summary TEXT,
            urgent_action_note TEXT,
            source_url TEXT,
            evidence_status TEXT,
            FOREIGN KEY (medicine_class_id)
                REFERENCES medicines(medicine_class_id)
        );

        CREATE TABLE IF NOT EXISTS medical_emergencies (
            emergency_id TEXT PRIMARY KEY,
            emergency_topic TEXT,
            warning_signs TEXT,
            escalation_guidance TEXT,
            source_url TEXT,
            evidence_status TEXT,
            localization_note TEXT
        );

        CREATE TABLE IF NOT EXISTS medical_sources (
            source_id TEXT PRIMARY KEY,
            publisher TEXT,
            resource_name TEXT,
            base_url TEXT,
            dataset_use TEXT,
            reuse_notes TEXT,
            technical_or_reference_url TEXT,
            last_checked TEXT
        );
    """)

    connection.commit()
    connection.close()

    print("All database tables created successfully.")


# CSV file and corresponding database table details
DATASET_CONFIG = [
    {
        "file": "medical_conditions.csv",
        "table": "medical_conditions",
        "columns": [
            "condition_id", "condition_name", "category", "description",
            "common_symptoms", "risk_factors", "documented_complications",
            "urgent_warning_signs", "reference_url", "evidence_status",
            "last_reviewed", "notes"
        ]
    },
    {
        "file": "medical_complications.csv",
        "table": "medical_complications",
        "columns": [
            "complication_id", "condition_id", "condition_name",
            "complication_name", "organ_system", "relationship_note",
            "severity_context", "reference_url", "evidence_status"
        ]
    },
    {
        "file": "medicines.csv",
        "table": "medicines",
        "columns": [
            "medicine_class_id", "medicine_class", "therapeutic_area",
            "general_use", "generic_examples", "important_safety_summary",
            "official_label_search_url", "evidence_status", "notes"
        ]
    },
    {
        "file": "condition_medicines.csv",
        "table": "condition_medicines",
        "columns": [
            "mapping_id", "condition_id", "medicine_class_id",
            "clinical_context_note", "recommendation_status",
            "source_review_required"
        ]
    },
    {
        "file": "medicine_safety.csv",
        "table": "medicine_safety",
        "columns": [
            "safety_id", "medicine_class_id", "medicine_class",
            "safety_topic", "summary", "urgent_action_note",
            "source_url", "evidence_status"
        ]
    },
    {
        "file": "medical_emergencies.csv",
        "table": "medical_emergencies",
        "columns": [
            "emergency_id", "emergency_topic", "warning_signs",
            "escalation_guidance", "source_url", "evidence_status",
            "localization_note"
        ]
    },
    {
        "file": "medical_sources.csv",
        "table": "medical_sources",
        "columns": [
            "source_id", "publisher", "resource_name", "base_url",
            "dataset_use", "reuse_notes", "technical_or_reference_url",
            "last_checked"
        ]
    }
]


def import_datasets():
    """Import all CSV datasets into SQLite."""

    connection = connect_db()
    cursor = connection.cursor()

    try:
        # Clear existing records in reverse order so foreign keys are respected.
        for dataset in reversed(DATASET_CONFIG):
            cursor.execute(f"DELETE FROM {dataset['table']}")

        # Import parent tables before dependent tables.
        for dataset in DATASET_CONFIG:
            file_path = DATASET_DIR / dataset["file"]
            table_name = dataset["table"]
            columns = dataset["columns"]

            if not file_path.exists():
                raise FileNotFoundError(
                    f"Dataset file not found: {file_path}"
                )

            with open(file_path, "r", encoding="utf-8-sig", newline="") as csv_file:
                reader = csv.DictReader(csv_file)

                if reader.fieldnames != columns:
                    raise ValueError(
                        f"Unexpected CSV columns in {dataset['file']}.\n"
                        f"Expected: {columns}\n"
                        f"Found: {reader.fieldnames}"
                    )

                placeholders = ", ".join(["?"] * len(columns))
                column_names = ", ".join(columns)

                query = (
                    f"INSERT INTO {table_name} "
                    f"({column_names}) VALUES ({placeholders})"
                )

                count = 0

                for row in reader:
                    values = [row.get(column) or "" for column in columns]
                    cursor.execute(query, values)
                    count += 1

                print(f"{dataset['file']}: {count} records imported.")

        connection.commit()
        print("\nAll datasets imported successfully.")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def show_record_counts():
    """Display the number of records in each table."""

    connection = connect_db()
    cursor = connection.cursor()

    print("\nDATABASE RECORD COUNTS")
    print("----------------------")

    for dataset in DATASET_CONFIG:
        table_name = dataset["table"]
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        count = cursor.fetchone()[0]
        print(f"{table_name}: {count}")

    connection.close()


def initialize_database():
    """Create tables and import datasets."""

    create_tables()
    import_datasets()
    show_record_counts()


if __name__ == "__main__":
    initialize_database()
