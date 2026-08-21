"""Cursor Cloud Agent client for internet search analysis."""

from __future__ import annotations

import logging
import os
import threading
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import requests
from requests.exceptions import Timeout as RequestsTimeout

from app import db
from app.cache_store import read_cache, write_cache

logger = logging.getLogger(__name__)

API_BASE = "https://api.cursor.com"
CACHE_KEY = "cursor_search_analysis"
KEY_FILE = db.DB_DIR / "cursor_api_key.txt"
MAX_ITEMS = 10
SNAPSHOT_RETENTION_DAYS = 90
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
    if response.status_code == 404:
        raise CursorAgentError("Cloud agent was not found.", status_code=404)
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


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat()


def _public_item(record: dict) -> dict:
    return {
        "id": record.get("id") or "",
        "query": record.get("query") or "",
        "follow_up": record.get("follow_up") or "",
        "agent_id": record.get("agent_id") or "",
        "run_id": record.get("run_id") or "",
        "status": record.get("status") or "",
        "error": record.get("error") or "",
        "url": record.get("url") or "",
        "started_at": record.get("started_at") or "",
        "updated_at": record.get("updated_at") or "",
        "expires_at": record.get("expires_at") or "",
        "duration_ms": record.get("duration_ms"),
    }


def _public_state(items: list[dict] | None = None, *, configured: bool | None = None) -> dict:
    if configured is None:
        configured = is_configured()
    return {
        "configured": configured,
        "max": MAX_ITEMS,
        "items": [_public_item(item) for item in (items or [])],
    }


def _new_item(query: str, *, follow_up: str = "") -> dict:
    now = db.utc_now_iso()
    return {
        "id": uuid.uuid4().hex,
        "query": query,
        "follow_up": follow_up,
        "agent_id": "",
        "run_id": "",
        "status": "STARTING",
        "result": "",
        "error": "",
        "url": "",
        "started_at": now,
        "updated_at": now,
        "expires_at": "",
        "duration_ms": None,
    }


def _load_items() -> list[dict]:
    data, _ = read_cache(CACHE_KEY)
    if not data:
        return []
    if isinstance(data.get("items"), list):
        return [item for item in data["items"] if isinstance(item, dict)]
    if data.get("status") or data.get("query"):
        legacy = dict(data)
        legacy.setdefault("id", legacy.get("agent_id") or uuid.uuid4().hex)
        return [legacy]
    return []


def _save_items(items: list[dict]) -> list[dict]:
    write_cache(CACHE_KEY, {"items": items})
    return items


def _find_item(items: list[dict], item_id: str) -> dict | None:
    for item in items:
        if item.get("id") == item_id:
            return item
    return None


def _replace_item(items: list[dict], updated: dict) -> list[dict]:
    replaced = False
    next_items = []
    for item in items:
        if item.get("id") == updated.get("id"):
            next_items.append(updated)
            replaced = True
        else:
            next_items.append(item)
    if not replaced:
        next_items.insert(0, updated)
    return next_items


def _is_starting_stale(record: dict) -> bool:
    started = _parse_iso(record.get("started_at") or "")
    if not started:
        return False
    age = datetime.now(timezone.utc) - started
    return age.total_seconds() > STARTING_STALE_SECONDS


def _is_expired(record: dict) -> bool:
    expires = _parse_iso(record.get("expires_at") or "")
    if not expires:
        return False
    return expires <= datetime.now(timezone.utc)


def _extract_expires_at(payload: dict, fallback_from: str | None = None) -> str:
    for key in ("expiresAt", "snapshotExpiresAt", "retentionExpiresAt"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value
    env = payload.get("env")
    if isinstance(env, dict):
        for key in ("expiresAt", "snapshotExpiresAt"):
            value = env.get(key)
            if isinstance(value, str) and value.strip():
                return value
    base = _parse_iso(
        fallback_from
        or payload.get("updatedAt")
        or payload.get("createdAt")
        or ""
    )
    if not base:
        base = datetime.now(timezone.utc)
    return _iso(base + timedelta(days=SNAPSHOT_RETENTION_DAYS))


def _mark_item_error(item: dict, message: str) -> dict:
    return {
        **item,
        "status": "ERROR",
        "error": message,
        "updated_at": db.utc_now_iso(),
    }


def _prune_and_refresh(items: list[dict], *, refresh: bool) -> list[dict]:
    kept: list[dict] = []
    changed = False
    configured = is_configured()

    for item in items:
        current = dict(item)
        if refresh and current.get("status") == "STARTING" and _is_starting_stale(current):
            current = _mark_item_error(
                current, "Cursor did not finish starting the cloud agent. Try again."
            )
            changed = True
        elif refresh and configured and current.get("status") in {"CREATING", "RUNNING"}:
            try:
                refreshed = refresh_item(current, persist=False)
            except CursorAgentError as exc:
                if exc.status_code == 404:
                    changed = True
                    continue
                current = _mark_item_error(current, str(exc))
                refreshed = current
            if refreshed is None:
                changed = True
                continue
            current = refreshed
            changed = True
        elif refresh and configured and current.get("agent_id") and not current.get("expires_at"):
            try:
                current = _apply_agent_expiry(current)
                changed = True
            except CursorAgentError as exc:
                if exc.status_code == 404:
                    changed = True
                    continue

        if _is_expired(current) or current.get("status") == "EXPIRED":
            changed = True
            continue
        kept.append(current)
        if current is not item:
            changed = True

    kept = kept[:MAX_ITEMS]
    if changed or len(kept) != len(items):
        _save_items(kept)
    return kept


def get_analysis(*, refresh: bool = True) -> dict:
    with _launch_lock:
        items = _load_items()
        items = _prune_and_refresh(items, refresh=refresh)
        return _public_state(items)


def start_analysis(query: str) -> dict:
    query = (query or "").strip()
    if len(query) < 3:
        raise CursorAgentError("Enter a topic of at least 3 characters.", status_code=400)
    if len(query) > 2000:
        raise CursorAgentError("Topic is too long (max 2000 characters).", status_code=400)

    with _launch_lock:
        items = _prune_and_refresh(_load_items(), refresh=True)
        if len(items) >= MAX_ITEMS:
            raise CursorAgentError(
                f"Limit of {MAX_ITEMS} searches reached. Delete one to start another.",
                status_code=409,
            )
        item = _new_item(query)
        items.insert(0, item)
        _save_items(items)

    threading.Thread(
        target=_launch_agent,
        args=(item["id"], query),
        name=f"cursor-search-{item['id'][:8]}",
        daemon=True,
    ).start()
    return get_analysis(refresh=False)


def follow_up_analysis(item_id: str, prompt: str) -> dict:
    prompt = (prompt or "").strip()
    if len(prompt) < 3:
        raise CursorAgentError("Enter a follow-up of at least 3 characters.", status_code=400)
    if len(prompt) > 2000:
        raise CursorAgentError("Follow-up is too long (max 2000 characters).", status_code=400)

    with _launch_lock:
        items = _prune_and_refresh(_load_items(), refresh=True)
        item = _find_item(items, item_id)
        if not item:
            raise CursorAgentError("Search not found.", status_code=404)
        if not item.get("agent_id"):
            raise CursorAgentError("This search has no Cursor agent to follow up on.", status_code=400)
        if item.get("status") in ACTIVE_STATUSES:
            raise CursorAgentError("This search is still running.", status_code=409)
        if item.get("status") != "FINISHED":
            raise CursorAgentError("Follow-up is only available after a finished search.", status_code=409)

        updated = {
            **item,
            "follow_up": prompt,
            "status": "STARTING",
            "error": "",
            "updated_at": db.utc_now_iso(),
            "duration_ms": None,
        }
        _save_items(_replace_item(items, updated))
        agent_id = item["agent_id"]

    threading.Thread(
        target=_launch_follow_up,
        args=(item_id, agent_id, prompt),
        name=f"cursor-follow-{item_id[:8]}",
        daemon=True,
    ).start()
    return get_analysis(refresh=False)


def rerun_analysis(item_id: str) -> dict:
    with _launch_lock:
        items = _prune_and_refresh(_load_items(), refresh=True)
        item = _find_item(items, item_id)
        if not item:
            raise CursorAgentError("Search not found.", status_code=404)
        if item.get("status") in ACTIVE_STATUSES:
            raise CursorAgentError("This search is still running.", status_code=409)
        query = (item.get("query") or "").strip()
        if len(query) < 3:
            raise CursorAgentError("This search has no topic to re-run.", status_code=400)

        updated = {
            **item,
            "follow_up": "",
            "status": "STARTING",
            "error": "",
            "updated_at": db.utc_now_iso(),
            "duration_ms": None,
        }
        _save_items(_replace_item(items, updated))
        agent_id = item.get("agent_id") or ""

    if agent_id:
        threading.Thread(
            target=_launch_follow_up,
            args=(item_id, agent_id, ANALYSIS_INSTRUCTIONS.format(query=query), True),
            name=f"cursor-rerun-{item_id[:8]}",
            daemon=True,
        ).start()
    else:
        threading.Thread(
            target=_launch_agent,
            args=(item_id, query),
            name=f"cursor-rerun-{item_id[:8]}",
            daemon=True,
        ).start()
    return get_analysis(refresh=False)


def delete_analysis(item_id: str) -> dict:
    with _launch_lock:
        items = _load_items()
        item = _find_item(items, item_id)
        if not item:
            items = _prune_and_refresh(items, refresh=False)
            return _public_state(items)
        remaining = [entry for entry in items if entry.get("id") != item_id]
        _save_items(remaining)
        return _public_state(remaining)


def refresh_item(record: dict, *, persist: bool = True) -> dict | None:
    if not record.get("agent_id") or not record.get("run_id"):
        return record

    try:
        run = _cursor_request(
            "GET",
            f"/v1/agents/{record['agent_id']}/runs/{record['run_id']}",
            timeout=GET_TIMEOUT,
        )
    except CursorAgentError:
        raise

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

    if status in TERMINAL_STATUSES or status in {"CREATING", "RUNNING"}:
        updated = _apply_agent_expiry(updated)

    if persist:
        with _launch_lock:
            items = _replace_item(_load_items(), updated)
            _save_items(items)
    return updated


def _apply_agent_expiry(item: dict) -> dict:
    agent_id = item.get("agent_id") or ""
    if not agent_id:
        return item
    try:
        agent = _cursor_request("GET", f"/v1/agents/{agent_id}", timeout=GET_TIMEOUT)
    except CursorAgentError as exc:
        if exc.status_code == 404:
            raise
        logger.warning("Could not read expiry for %s: %s", agent_id, exc)
        if not item.get("expires_at"):
            item = {
                **item,
                "expires_at": _extract_expires_at({}, item.get("updated_at")),
            }
        return item

    expires_at = _extract_expires_at(
        agent,
        item.get("updated_at") or agent.get("updatedAt"),
    )
    url = agent.get("url") or item.get("url") or f"https://cursor.com/agents/{agent_id}"
    return {**item, "expires_at": expires_at, "url": url}


def _update_item(item_id: str, mutator) -> dict | None:
    with _launch_lock:
        items = _load_items()
        item = _find_item(items, item_id)
        if not item:
            return None
        updated = mutator(item)
        if updated is None:
            remaining = [entry for entry in items if entry.get("id") != item_id]
            _save_items(remaining)
            return None
        _save_items(_replace_item(items, updated))
        return updated


def _store_launched_agent(current: dict, payload: dict) -> dict:
    agent = payload.get("agent") or {}
    run = payload.get("run") or payload
    agent_id = agent.get("id") or current.get("agent_id") or ""
    run_id = run.get("id") or agent.get("latestRunId") or ""
    if not agent_id or not run_id:
        raise CursorAgentError("Cursor created an agent without ids.")

    updated = {
        **current,
        "agent_id": agent_id,
        "run_id": run_id,
        "status": run.get("status") or "CREATING",
        "error": "",
        "url": agent.get("url") or current.get("url") or f"https://cursor.com/agents/{agent_id}",
        "updated_at": run.get("updatedAt") or db.utc_now_iso(),
        "expires_at": _extract_expires_at(
            agent,
            run.get("updatedAt") or current.get("updated_at"),
        ),
    }
    return _apply_agent_expiry(updated)


def _launch_agent(item_id: str, query: str) -> None:
    current = _update_item(item_id, lambda item: item)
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
        _update_item(item_id, lambda item: _store_launched_agent(item, payload))
        logger.info("Started Cursor search analysis agent for %s", item_id)
    except CursorAgentError as exc:
        logger.warning("Cursor search analysis failed to start: %s", exc)
        _update_item(item_id, lambda item: _mark_item_error(item, str(exc)))
    except Exception:
        logger.exception("Unexpected Cursor search analysis failure")
        _update_item(
            item_id,
            lambda item: _mark_item_error(item, "Could not start the Cursor cloud agent."),
        )


def _launch_follow_up(
    item_id: str,
    agent_id: str,
    prompt: str,
    is_rerun: bool = False,
) -> None:
    current = _update_item(item_id, lambda item: item)
    if not current or current.get("status") != "STARTING":
        return
    if current.get("agent_id") and current.get("agent_id") != agent_id:
        return
    try:
        payload = _cursor_request(
            "POST",
            f"/v1/agents/{agent_id}/runs",
            json={"prompt": {"text": prompt}},
            timeout=FOLLOW_UP_TIMEOUT,
            retries=1,
        )
        _update_item(item_id, lambda item: _store_launched_agent(item, payload))
    except CursorAgentError as exc:
        if is_rerun and exc.status_code in {404, 409}:
            logger.info("Re-run falling back to a new agent for %s: %s", item_id, exc)
            _launch_agent(item_id, current.get("query") or "")
            return
        logger.warning("Cursor search follow-up failed to start: %s", exc)
        _update_item(item_id, lambda item: _mark_item_error(item, str(exc)))
    except Exception:
        logger.exception("Unexpected Cursor follow-up failure")
        _update_item(
            item_id,
            lambda item: _mark_item_error(item, "Could not start the Cursor follow-up."),
        )
