from backend.api.dashboard_security import verify_dashboard_access

import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.encoders import jsonable_encoder

from backend.api.security import verify_api_key
from backend.database.connection import get_db_connection

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api",
    tags=["Dashboard Data"],
    dependencies=[Depends(verify_dashboard_access)]
)


def fetch_data(query, params=()):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, params)

        return cursor.fetchall()

    except Exception:
        logger.error("Dashboard data retrieval failed.")

        raise HTTPException(
            status_code=503,
            detail="Database service unavailable."
        )

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None:
            connection.close()


def validate_call_id(call_id):

    if not call_id.strip() or len(call_id) > 100:
        raise HTTPException(
            status_code=422,
            detail="Invalid call ID."
        )


@router.get("/calls")
def list_calls(
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0)
):

    records = fetch_data(
        """
        SELECT
            c.call_id,
            c.preferred_language,
            c.user_sentiment,
            c.call_successful,
            c.duration_seconds,
            c.created_at,
            j.status AS investigation_status
        FROM call_records c
        LEFT JOIN investigation_jobs j
            ON c.call_id = j.call_id
        ORDER BY c.created_at DESC, c.id DESC
        LIMIT %s OFFSET %s
        """,
        (limit, offset)
    )

    return jsonable_encoder({
        "returned_count": len(records),
        "calls": records,
        "limit": limit,
        "offset": offset,
        "is_simulated": True
    })


@router.get("/calls/{call_id}")
def call_details(call_id: str):

    validate_call_id(call_id)

    records = fetch_data(
        """
        SELECT
            c.call_id,
            c.sanitized_transcript,
            c.call_summary,
            c.preferred_language,
            c.user_sentiment,
            c.call_successful,
            c.duration_seconds,
            c.created_at,
            j.status AS investigation_status,
            j.attempt_count
        FROM call_records c
        LEFT JOIN investigation_jobs j
            ON c.call_id = j.call_id
        WHERE c.call_id = %s
        """,
        (call_id,)
    )

    if not records:
        raise HTTPException(
            status_code=404,
            detail="Call record not found."
        )

    return jsonable_encoder({
        **records[0],
        "is_simulated": True
    })


@router.get("/investigations")
def list_investigations(
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0)
):

    records = fetch_data(
        """
        SELECT
            i.call_id,
            i.fraud_category,
            i.transaction_amount,
            i.risk_level,
            i.human_escalation_required,
            i.callback_requested,
            i.created_at,
            f.complaint_reference_id,
            j.status AS investigation_status
        FROM investigation_results i
        LEFT JOIN fraud_complaints f
            ON i.call_id = f.call_id
        LEFT JOIN investigation_jobs j
            ON i.call_id = j.call_id
        WHERE i.is_simulated = TRUE
        ORDER BY i.created_at DESC, i.id DESC
        LIMIT %s OFFSET %s
        """,
        (limit, offset)
    )

    return jsonable_encoder({
        "returned_count": len(records),
        "investigations": records,
        "limit": limit,
        "offset": offset,
        "is_simulated": True
    })


@router.get("/investigations/{call_id}")
def investigation_details(call_id: str):

    validate_call_id(call_id)

    records = fetch_data(
        """
        SELECT
            i.*,
            f.complaint_reference_id,
            j.status AS investigation_status
        FROM investigation_results i
        LEFT JOIN fraud_complaints f
            ON i.call_id = f.call_id
        LEFT JOIN investigation_jobs j
            ON i.call_id = j.call_id
        WHERE i.call_id = %s
            AND i.is_simulated = TRUE
        """,
        (call_id,)
    )

    if not records:
        raise HTTPException(
            status_code=404,
            detail="Investigation not found."
        )

    return jsonable_encoder(records[0])
