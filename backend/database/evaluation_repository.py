import json

from backend.database.connection import get_db_connection
from backend.api.privacy import sanitize_text
from backend.evaluation.conversation_evaluator import (
    ConversationEvaluation,
    calculate_overall_score,
    METRIC_WEIGHTS
)


def save_evaluation_result(call_id: str, evaluation: dict):

    if not isinstance(call_id, str) or not call_id.strip():
        raise ValueError("Valid call ID is required.")

    if len(call_id) > 100:
        raise ValueError("Invalid call ID length.")

    if evaluation.get("is_simulated") is not True:
        raise ValueError("Only simulated evaluations are supported.")

    validated = ConversationEvaluation.model_validate({
        key: value
        for key, value in evaluation.items()
        if key not in {"overall_score", "is_simulated"}
    }).model_dump()

    overall_score = calculate_overall_score(validated)

    notes = sanitize_text(json.dumps({
        "strengths": validated["strengths"],
        "improvement_areas": validated["improvement_areas"],
        "evaluation_notes": validated["evaluation_notes"]
    }, ensure_ascii=False))

    if len(notes.encode("utf-8")) > 65535:
        raise ValueError("Evaluation notes exceed storage limit.")

    connection = get_db_connection()
    cursor = None

    try:
        connection.start_transaction()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT id FROM call_records
            WHERE call_id = %s
            FOR UPDATE
            """,
            (call_id,)
        )

        if cursor.fetchone() is None:
            raise ValueError("Call record not found.")

        cursor.execute(
            """
            INSERT INTO evaluation_results (
                call_id,
                context_retention_score,
                fraud_identification_score,
                safety_guidance_score,
                response_relevance_score,
                privacy_compliance_score,
                hallucination_detected,
                overall_score,
                evaluation_notes
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                call_id,
                validated["context_retention_score"],
                validated["fraud_identification_score"],
                validated["safety_guidance_score"],
                validated["response_relevance_score"],
                validated["privacy_compliance_score"],
                validated["hallucination_detected"],
                overall_score,
                notes
            )
        )

        evaluation_id = cursor.lastrowid
        connection.commit()

        return {
            "saved": True,
            "evaluation_id": evaluation_id,
            "call_id": call_id,
            "overall_score": overall_score,
            "is_simulated": True
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()

        connection.close()


def get_latest_evaluation(call_id: str):

    connection = get_db_connection()
    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT *
            FROM evaluation_results
            WHERE call_id = %s
            ORDER BY id DESC
            LIMIT 1
            """,
            (call_id,)
        )

        record = cursor.fetchone()

        if record is None:
            return None

        for metric in METRIC_WEIGHTS:
            record[metric] = float(record[metric])

        record["overall_score"] = float(
            record["overall_score"]
        )

        record["hallucination_detected"] = bool(
            record["hallucination_detected"]
        )

        record["evaluation_notes"] = json.loads(
            record["evaluation_notes"]
        )

        record["is_simulated"] = True

        return record

    finally:
        if cursor is not None:
            cursor.close()

        connection.close()
