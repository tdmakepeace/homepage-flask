"""Cursor Cloud Agent client for internet search analysis."""

from __future__ import annotations

import logging
import os
import threading
from datetime import datetime, timezone
from typing import Any

import requests
from requests.exceptions import Timeout as RequestsTimeout

from app import db
from app.cache_store import clear_cache, read_cache, write_cache

logger = logging.getLogger(__name__)

API_BASE = "https://api.cursor.com"
CACHE_KEY = "cursor_search_analysis"
KEY_FILE = db.DB_DIR / "cursor_api_key.txt"
TERMINAL_STATUSES = frozenset({"FINISHED", "ERROR", "CANCELLED", "EXPIRED"})
ACTIVE_STATUSES = frozenset({"STARTING", "CREATING", "RUNNING"})
STARTING_STALE_SECONDS = 180
GET_TIMEOUT = (8, 20)
CREATE_TIMEOUT = (10, 120)
FOLLOW_UP_TIMEOUT = (10, 90)

ANALYSIS_INSTRUCTIONS = """You are a research analyst running as a no-repo Cursor cloud agent.
Do not write, edit, or commit code. Do not open a pull request.

Search the live internet for current, reliable information about the topic below.
Use web search and open source pages as needed. Prefer primary sources and
recent reporting. Do not invent facts, quotes, or URLs.

Topic:
{query}

Write a concise briefing with these sections:
1. Summary — 2-4 sentences
2. Key findings — bullet points
3. Sources — named outlets with full https URLs
4. Uncertainties — what is disputed, unverified, or still developing
"""

_launch_lock = threading.Lock()


class CursorAgentError(Exception):
    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


def get_cursor_api_key() -> str | None:
    env_key = (os.environ.get("CURSOR_API_KEY") or "").strip()
    if env_key:
        return env_key

    setting = (db.get_setting("cursor_api_key") or "").strip()
    if setting:
        return setting

    if KEY_FILE.exists():
        file_key = KEY_FILE.read_text(encoding="utf-8").strip()
        if file_key:
            return file_key
    return None


def is_configured() -> bool:
    return bool(get_cursor_api_key())


def _auth_headers() -> dict[str, str]:
    api_key = get_cursor_api_key()
    if not api_key:
        raise CursorAgentError(
            "Cursor API key is not configured. Set CURSOR_API_KEY, the "
            "cursor_api_key setting, or db/cursor_api_key.txt.",
            status_code=503,
        )
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": "homepage-search-analysis",
    }


def _cursor_request(method: str, path: str, **kwargs: Any) -> dict:
    timeout = kwargs.pop("timeout", GET_TIMEOUT)
    retries = int(kwargs.pop("retries", 0))
    last_exc: Exception | None = None

    for attempt in range(retries + 1):
        try:
            response = requests.request(
                method,
                f"{API_BASE}{path}",
                headers=_auth_headers(),
                timeout=timeout,
                **kwargs,
            )
            break
        except RequestsTimeout as exc:
            last_exc = exc
            logger.warning(
                "Cursor API %s %s timed out (attempt %s/%s)",
                method,
                path,
                attempt + 1,
                retries + 1,
            )
            if attempt >= retries:
                raise CursorAgentError(
                    "Cursor took too long to start the cloud agent. Try again in a moment."
                ) from exc
        except requests.RequestException as exc:
            raise CursorAgentError(f"Could not reach Cursor API: {exc}") from exc
    else:
        raise CursorAgentError(
            "Cursor took too long to start the cloud agent. Try again in a moment."
        ) from last_exc

    if response.status_code == 401:
        raise CursorAgentError("Cursor API key was rejected.", status_code=401)

    if response.status_code >= 400:
        detail = _error_detail(response)
        raise CursorAgentError(
            detail or f"Cursor API returned HTTP {response.status_code}",
            status_code=502,
        )

    if not response.content:
        return {}
    try:
        payload = response.json()
    except ValueError as exc:
        raise CursorAgentError("Cursor API returned invalid JSON.") from exc
    if not isinstance(payload, dict):
        raise CursorAgentError("Cursor API returned an unexpected payload.")
    return payload


def _error_detail(response: requests.Response) -> str:
    try:
        payload = response.json()
    except ValueError:
        return (response.text or "").strip()[:300]
    if isinstance(payload, dict):
        for key in ("message", "error", "detail"):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return ""


def _public_view(record: dict | None, *, configured: bool | None = None) -> dict:
    record = dict(record or {})
    if configured is None:
        configured = is_configured()
    return {
        "configured": configured,
        "query": record.get("query") or "",
        "follow_up": record.get("follow_up") or "",
        "agent_id": record.get("agent_id") or "",
        "run_id": record.get("run_id") or "",
        "status": record.get("status") or "",
        "result": record.get("result") or "",
        "error": record.get("error") or "",
        "url": record.get("url") or "",
        "started_at": record.get("started_at") or "",
        "updated_at": record.get("updated_at") or "",
        "duration_ms": record.get("duration_ms"),
    }


def _parse_iso(value: str) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _is_starting_stale(record: dict) -> bool:
    started = _parse_iso(record.get("started_at") or "")
    if not started:
        return False
    age = datetime.now(timezone.utc) - started
    return age.total_seconds() > STARTING_STALE_SECONDS


def _mark_error(record: dict, message: str) -> dict:
    updated = {
        **record,
        "status": "ERROR",
        "error": message,
        "updated_at": db.utc_now_iso(),
    }
    write_cache(CACHE_KEY, updated)
    return updated


def get_analysis(*, refresh: bool = True) -> dict:
    configured = is_configured()
    record, _fetched_at = read_cache(CACHE_KEY)
    if not record:
        return _public_view(None, configured=configured)

    if refresh and record.get("status") == "STARTING" and _is_starting_stale(record):
        record = _mark_error(
            record,
            "Cursor did not finish starting the cloud agent. Try again.",
        )
    elif refresh and configured and record.get("status") in {"CREATING", "RUNNING"}:
        record = refresh_analysis(record)
    return _public_view(record, configured=configured)


def start_analysis(query: str) -> dict:
    query = (query or "").strip()
    if len(query) < 3:
        raise CursorAgentError("Enter a topic of at least 3 characters.", status_code=400)
    if len(query) > 2000:
        raise CursorAgentError("Topic is too long (max 2000 characters).", status_code=400)

    with _launch_lock:
        current, _ = read_cache(CACHE_KEY)
        if current and current.get("status") in ACTIVE_STATUSES:
            if current.get("status") == "STARTING" and _is_starting_stale(current):
                _mark_error(
                    current,
                    "Cursor did not finish starting the cloud agent. Try again.",
                )
            else:
                raise CursorAgentError(
                    "A search analysis is already running. Wait for it to finish.",
                    status_code=409,
                )

        record = {
            "query": query,
            "follow_up": "",
            "agent_id": "",
            "run_id": "",
            "status": "STARTING",
            "result": "",
            "error": "",
            "url": "",
            "started_at": db.utc_now_iso(),
            "updated_at": db.utc_now_iso(),
            "duration_ms": None,
        }
        write_cache(CACHE_KEY, record)

    thread = threading.Thread(
        target=_launch_agent,
        args=(query,),
        name="cursor-search-analysis",
        daemon=True,
    )
    thread.start()
    return _public_view(record)


def clear_analysis() -> dict:
    with _launch_lock:
        current, _ = read_cache(CACHE_KEY)
        if current and current.get("status") in ACTIVE_STATUSES:
            raise CursorAgentError(
                "A search analysis is still running. Wait for it to finish before deleting.",
                status_code=409,
            )
        clear_cache(CACHE_KEY)
    return _public_view(None)


def follow_up_analysis(prompt: str) -> dict:
    prompt = (prompt or "").strip()
    if len(prompt) < 3:
        raise CursorAgentError("Enter a follow-up of at least 3 characters.", status_code=400)
    if len(prompt) > 2000:
        raise CursorAgentError("Follow-up is too long (max 2000 characters).", status_code=400)

    with _launch_lock:
        current, _ = read_cache(CACHE_KEY)
        if not current or not current.get("agent_id"):
            raise CursorAgentError(
                "Start a search analysis before asking a follow-up.",
                status_code=400,
            )
        if current.get("status") in ACTIVE_STATUSES:
            raise CursorAgentError(
                "A search analysis is already running. Wait for it to finish.",
                status_code=409,
            )
        if current.get("status") != "FINISHED":
            raise CursorAgentError(
                "The previous analysis did not finish successfully.",
                status_code=409,
            )

        record = {
            **current,
            "follow_up": prompt,
            "status": "STARTING",
            "result": "",
            "error": "",
            "updated_at": db.utc_now_iso(),
            "duration_ms": None,
        }
        write_cache(CACHE_KEY, record)
        agent_id = current["agent_id"]

    thread = threading.Thread(
        target=_launch_follow_up,
        args=(agent_id, prompt),
        name="cursor-search-follow-up",
        daemon=True,
    )
    thread.start()
    return _public_view(record)


def refresh_analysis(record: dict | None = None) -> dict:
    if record is None:
        record, _ = read_cache(CACHE_KEY)
    if not record or not record.get("agent_id") or not record.get("run_id"):
        return record or {}

    run = _cursor_request(
        "GET",
        f"/v1/agents/{record['agent_id']}/runs/{record['run_id']}",
        timeout=GET_TIMEOUT,
    )
    status = (run.get("status") or record.get("status") or "").upper()
    result_text = run.get("result") or ""
    if isinstance(result_text, dict):
        result_text = result_text.get("text") or ""

    updated = {
        **record,
        "status": status,
        "result": result_text or record.get("result") or "",
        "updated_at": run.get("updatedAt") or db.utc_now_iso(),
        "duration_ms": run.get("durationMs"),
    }
    if status == "ERROR":
        updated["error"] = result_text or "The cloud agent run failed."
    elif status in {"CANCELLED", "EXPIRED"}:
        updated["error"] = f"The cloud agent run was {status.lower()}."
    elif status == "FINISHED":
        updated["error"] = ""

    write_cache(CACHE_KEY, updated)
    return updated


def _store_launched_agent(current: dict, payload: dict) -> dict:
    agent = payload.get("agent") or {}
    run = payload.get("run") or payload
    agent_id = agent.get("id") or current.get("agent_id") or ""
    run_id = run.get("id") or agent.get("latestRunId") or ""
    if not agent_id or not run_id:
        raise CursorAgentError("Cursor created an agent without ids.")

    record = {
        **current,
        "agent_id": agent_id,
        "run_id": run_id,
        "status": run.get("status") or "CREATING",
        "error": "",
        "url": agent.get("url") or current.get("url") or f"https://cursor.com/agents/{agent_id}",
        "updated_at": run.get("updatedAt") or db.utc_now_iso(),
    }
    write_cache(CACHE_KEY, record)
    return record


def _launch_agent(query: str) -> None:
    current, _ = read_cache(CACHE_KEY)
    if not current or current.get("query") != query or current.get("status") != "STARTING":
        return
    try:
        payload = _cursor_request(
            "POST",
            "/v1/agents",
            json={
                "prompt": {"text": ANALYSIS_INSTRUCTIONS.format(query=query)},
                "name": f"Search: {query[:80]}",
            },
            timeout=CREATE_TIMEOUT,
            retries=1,
        )
        _store_launched_agent(current, payload)
        logger.info("Started Cursor search analysis agent %s", payload.get("agent", {}).get("id"))
    except CursorAgentError as exc:
        logger.warning("Cursor search analysis failed to start: %s", exc)
        latest, _ = read_cache(CACHE_KEY)
        if latest and latest.get("query") == query and latest.get("status") == "STARTING":
            _mark_error(latest, str(exc))
    except Exception:
        logger.exception("Unexpected Cursor search analysis failure")
        latest, _ = read_cache(CACHE_KEY)
        if latest and latest.get("query") == query and latest.get("status") == "STARTING":
            _mark_error(latest, "Could not start the Cursor cloud agent.")


def _launch_follow_up(agent_id: str, prompt: str) -> None:
    current, _ = read_cache(CACHE_KEY)
    if (
        not current
        or current.get("agent_id") != agent_id
        or current.get("follow_up") != prompt
        or current.get("status") != "STARTING"
    ):
        return
    try:
        payload = _cursor_request(
            "POST",
            f"/v1/agents/{agent_id}/runs",
            json={"prompt": {"text": prompt}},
            timeout=FOLLOW_UP_TIMEOUT,
            retries=1,
        )
        _store_launched_agent(current, payload)
    except CursorAgentError as exc:
        logger.warning("Cursor search follow-up failed to start: %s", exc)
        latest, _ = read_cache(CACHE_KEY)
        if latest and latest.get("follow_up") == prompt and latest.get("status") == "STARTING":
            _mark_error(latest, str(exc))
    except Exception:
        logger.exception("Unexpected Cursor follow-up failure")
        latest, _ = read_cache(CACHE_KEY)
        if latest and latest.get("follow_up") == prompt and latest.get("status") == "STARTING":
            _mark_error(latest, "Could not start the Cursor follow-up.")
