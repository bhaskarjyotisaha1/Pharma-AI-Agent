
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "pharma_ai_agent.db"


def test_database():

    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    cursor = connection.cursor()

    print("\n========== PHARMA AI DATABASE TEST ==========\n")

    # Test 1: Check database tables
    cursor.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name NOT LIKE 'sqlite_%'
        ORDER BY name
    """)

    tables = [row[0] for row in cursor.fetchall()]

    expected_tables = [
        "medical_conditions",
        "medical_complications",
        "medicines",
        "condition_medicines",
        "medicine_safety",
        "medical_emergencies",
        "medical_sources"
    ]

    if all(table in tables for table in expected_tables):
        print("TEST 1 PASSED: All seven tables exist.")
    else:
        print("TEST 1 FAILED: Some tables are missing.")

    # Test 2: Check total records
    total_records = 0

    for table in expected_tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        total_records += count
        print(f"{table}: {count}")

    if total_records == 274:
        print("\nTEST 2 PASSED: All 274 records are available.")
    else:
        print("\nTEST 2 FAILED: Record count mismatch.")

    # Test 3: Check foreign key relationships
    cursor.execute("PRAGMA foreign_key_check")
    foreign_key_errors = cursor.fetchall()

    if not foreign_key_errors:
        print("TEST 3 PASSED: No foreign key errors.")
    else:
        print("TEST 3 FAILED:", foreign_key_errors)

    # Test 4: Test condition and complication relationship
    cursor.execute("""
        SELECT
            c.condition_name,
            COUNT(mc.complication_id)
        FROM medical_conditions c
        LEFT JOIN medical_complications mc
            ON c.condition_id = mc.condition_id
        GROUP BY c.condition_id
        ORDER BY c.condition_name
        LIMIT 5
    """)

    print("\nSample condition-complication relationships:")

    for row in cursor.fetchall():
        print(row)

    # Test 5: Test condition and medicine relationship
    cursor.execute("""
        SELECT
            c.condition_name,
            m.medicine_class
        FROM condition_medicines cm
        JOIN medical_conditions c
            ON cm.condition_id = c.condition_id
        JOIN medicines m
            ON cm.medicine_class_id = m.medicine_class_id
        LIMIT 5
    """)

    print("\nSample condition-medicine mappings:")

    for row in cursor.fetchall():
        print(row)

    print("\n========== DATABASE TEST COMPLETED ==========\n")

    connection.close()


if __name__ == "__main__":
    test_database()
