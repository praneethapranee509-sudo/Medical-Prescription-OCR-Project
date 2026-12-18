
import os
import sqlite3
import json

DATABASE_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "prescriptions.db"
)


def create_database():

    connection = sqlite3.connect(DATABASE_PATH)

    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS prescriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT NOT NULL,
            image_filename TEXT,
            recognized_text TEXT,
            confidence REAL,
            medicine_details TEXT
        )
    """)

    connection.commit()
    connection.close()


def save_prescription(
    patient_id,
    image_filename,
    recognized_text,
    confidence,
    medicine_details
):

    connection = sqlite3.connect(DATABASE_PATH)

    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO prescriptions (
            patient_id,
            image_filename,
            recognized_text,
            confidence,
            medicine_details
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        patient_id,
        image_filename,
        recognized_text,
        confidence,
        json.dumps(medicine_details)
    ))

    connection.commit()
    connection.close()


def get_patient_history(patient_id):

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM prescriptions
        WHERE patient_id = ?
        ORDER BY id DESC
    """, (patient_id,))

    rows = cursor.fetchall()

    connection.close()

    records = []

    for row in rows:
        record = dict(row)
        record["medicine_details"] = json.loads(
            record["medicine_details"]
        )
        records.append(record)

    return records
