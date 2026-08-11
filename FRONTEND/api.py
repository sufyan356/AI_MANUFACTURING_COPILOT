"""
API client for AI Manufacturing Decision Copilot.

This file handles communication between
Streamlit frontend and FastAPI backend.
"""

import requests


# ============================================================
# BACKEND CONFIGURATION
# ============================================================

BACKEND_URL = "https://sofsticahackathon-production.up.railway.app"

QUERY_ENDPOINT = f"{BACKEND_URL}/api/query"
HEALTH_ENDPOINT = f"{BACKEND_URL}/api/health"


# ============================================================
# HEALTH CHECK
# ============================================================

def check_backend_health() -> bool:
    """
    Check whether the FastAPI backend is running.
    """

    try:
        response = requests.get(
            HEALTH_ENDPOINT,
            timeout=5,
        )

        return response.status_code == 200

    except requests.RequestException:
        return False


# ============================================================
# MANUFACTURING QUERY
# ============================================================

def query_manufacturing(user_query: str) -> dict:
    """
    Send a manufacturing query to FastAPI.

    Args:
        user_query: User's natural-language question.

    Returns:
        Backend JSON response.
    """

    payload = {
        "query": user_query,
    }

    try:
        response = requests.post(
            QUERY_ENDPOINT,
            json=payload,
            timeout=180,
        )

    except requests.ConnectionError as exc:

        raise RuntimeError(
            "Unable to connect to the FastAPI backend. "
            "Make sure the backend is running on "
            "https://sofsticahackathon-production.up.railway.app"
        ) from exc

    except requests.Timeout as exc:

        raise RuntimeError(
            "The backend took too long to respond. "
            "Please try again."
        ) from exc

    except requests.RequestException as exc:

        raise RuntimeError(
            f"Request failed: {str(exc)}"
        ) from exc

    # --------------------------------------------------------
    # SUCCESS
    # --------------------------------------------------------

    if response.status_code == 200:

        return response.json()

    # --------------------------------------------------------
    # ERROR RESPONSE
    # --------------------------------------------------------

    try:

        error_data = response.json()

        detail = error_data.get(
            "detail",
            "Unknown backend error.",
        )

    except ValueError:

        detail = (
            response.text
            or "Unknown backend error."
        )

    raise RuntimeError(
        f"Backend error ({response.status_code}): {detail}"
    )