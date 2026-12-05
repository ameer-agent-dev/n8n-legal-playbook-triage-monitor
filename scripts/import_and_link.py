#!/usr/bin/env python3
"""Idempotent importer & cross-workflow linker for n8n-legal-playbook-triage-monitor.

Imports ONLY workflows prefixed with "Legal Ops:" into localhost n8n without
touching any other workflows, assigns tag "legal-ops", activates the shared Error
Handler first, and resolves all Execute Workflow and errorWorkflow IDs in two passes.

Auth modes (auto-detected):
  1. N8N_API_KEY (Public REST API /api/v1/*)
  2. N8N_SESSION_COOKIE (Pre-authenticated session cookie for /rest/*)
  3. N8N_UI_EMAIL + N8N_UI_PASSWORD (Self-hosted session login /rest/login)

100% Python 3 standard library.
"""
from __future__ import annotations

import json
import os
import pathlib
import sys
import urllib.error
import urllib.request
from typing import Any

REPO_DIR = pathlib.Path(__file__).resolve().parent.parent
WORKFLOWS_DIR = REPO_DIR / "workflows"
TAG_NAME = 'legal-ops'
TITLE_PREFIX = 'Legal Ops:'
# (REF_TOKEN, filename) — Error Handler workflow listed first
IMPORT_ORDER: list[tuple[str, str]] = [('ERROR_DLQ', '07_legal_error_redacted_audit_dlq.json'), ('COUNSEL_ALERT', '02_internal_counsel_alert_adapter.json'), ('INGRESS_ARCHIVE', '01_contract_ingress_archive_adapter.json'), ('PLAYBOOK_TRIAGE', '04_playbook_diff_triage_dossier.json'), ('INTAKE_METADATA', '03_contract_intake_metadata_capture.json'), ('RENEWAL_SENTINEL', '05_auto_renewal_opt_out_sentinel.json'), ('FEDREG_DRIFT', '06_federal_register_drift_monitor.json')]


def load_dotenv(path: pathlib.Path) -> dict[str, str]:
    vals: dict[str, str] = {}
    if not path.is_file():
        return vals
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        vals[k.strip()] = v.strip().strip('"').strip("'")
    return vals


def replace_tokens(obj: Any, replacements: dict[str, str]) -> Any:
    if isinstance(obj, str):
        for tok, val in replacements.items():
            if tok in obj:
                obj = obj.replace(tok, val)
        return obj
    if isinstance(obj, list):
        return [replace_tokens(x, replacements) for x in obj]
    if isinstance(obj, dict):
        return {k: replace_tokens(v, replacements) for k, v in obj.items()}
    return obj


class N8nClient:
    def __init__(
        self,
        base_url: str,
        api_key: str = "",
        cookie: str = "",
        email: str = "",
        password: str = "",
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.cookie = cookie
        self.mode = "api" if api_key else "rest"
        if self.mode == "rest" and not self.cookie:
            if not email or not password:
                raise RuntimeError("Set N8N_API_KEY, N8N_SESSION_COOKIE, or N8N_UI_EMAIL + N8N_UI_PASSWORD")
            self._login(email, password)

    def _login(self, email: str, password: str) -> None:
        data = json.dumps({"emailOrLdapLoginId": email, "password": password}).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/rest/login",
            data=data,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as r:
            cookies = r.headers.get_all("Set-Cookie") or []
            self.cookie = "; ".join(c.split(";", 1)[0] for c in cookies)
        if not self.cookie:
            raise RuntimeError("Login succeeded but no session cookie returned")

    def request(self, method: str, path: str, payload: Any = None) -> tuple[int, Any]:
        headers = {"Accept": "application/json"}
        if self.mode == "api":
            headers["X-N8N-API-KEY"] = self.api_key
        else:
            headers["Cookie"] = self.cookie
        data = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read().decode("utf-8", errors="replace")
                return r.status, json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", errors="replace")
            try:
                return e.code, json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                return e.code, raw

    def list_workflows(self) -> list[dict[str, Any]]:
        path = "/api/v1/workflows?limit=250" if self.mode == "api" else "/rest/workflows"
        st, body = self.request("GET", path)
        if st != 200:
            raise RuntimeError(f"Failed to list workflows: HTTP {st} {body}")
        return body.get("data", body) if isinstance(body, dict) else body

    def ensure_tag(self, name: str) -> str | None:
        path = "/api/v1/tags" if self.mode == "api" else "/rest/tags"
        st, body = self.request("GET", path)
        items = (body.get("data", body) if isinstance(body, dict) else body) or []
        for t in items:
            if t.get("name") == name:
                return str(t["id"])
        st, created = self.request("POST", path, {"name": name})
        if st in (200, 201):
            obj = created.get("data", created) if isinstance(created, dict) else created
            return str(obj["id"])
        return None

    def upsert_workflow(self, item: dict[str, Any], existing_id: str | None, tag_id: str | None) -> tuple[str, str]:
        payload: dict[str, Any] = {
            "name": item["name"],
            "nodes": item["nodes"],
            "connections": item["connections"],
            "settings": item.get("settings", {"executionOrder": "v1"}),
        }
        if self.mode == "rest":
            if tag_id:
                payload["tags"] = [tag_id]
            if existing_id:
                st, body = self.request("PATCH", f"/rest/workflows/{existing_id}", payload)
            else:
                payload["active"] = False
                st, body = self.request("POST", "/rest/workflows", payload)
        else:
            if existing_id:
                st, body = self.request("PUT", f"/api/v1/workflows/{existing_id}", payload)
            else:
                st, body = self.request("POST", "/api/v1/workflows", payload)
            if st in (200, 201) and tag_id:
                obj = body.get("data", body) if isinstance(body, dict) else body
                wid = str(obj["id"])
                self.request("PUT", f"/api/v1/workflows/{wid}/tags", [{"id": tag_id}])
                return wid, str(obj.get("versionId", ""))

        if st not in (200, 201):
            raise RuntimeError(f"Upsert failed for {item['name']}: HTTP {st} {body}")
        obj = body.get("data", body) if isinstance(body, dict) else body
        return str(obj["id"]), str(obj.get("versionId", ""))

    def activate_workflow(self, wid: str, version_id: str = "") -> None:
        if self.mode == "api":
            self.request("POST", f"/api/v1/workflows/{wid}/activate", {})
        else:
            body = {"versionId": version_id} if version_id else {}
            st, _ = self.request("POST", f"/rest/workflows/{wid}/activate", body)
            if st not in (200, 201):
                self.request("PATCH", f"/rest/workflows/{wid}", {"active": True})


def main() -> int:
    env = {}
    for p in (REPO_DIR / "docker" / ".env", REPO_DIR / ".env"):
        env.update(load_dotenv(p))
    base_url = os.environ.get("N8N_BASE_URL") or env.get("N8N_BASE_URL") or "http://localhost:5678"
    api_key = os.environ.get("N8N_API_KEY") or env.get("N8N_API_KEY") or ""
    cookie = os.environ.get("N8N_SESSION_COOKIE") or ""
    email = os.environ.get("N8N_UI_EMAIL") or env.get("N8N_UI_EMAIL") or ""
    password = os.environ.get("N8N_UI_PASSWORD") or env.get("N8N_UI_PASSWORD") or ""

    client = N8nClient(base_url, api_key=api_key, cookie=cookie, email=email, password=password)
    existing = {w["name"]: str(w["id"]) for w in client.list_workflows() if str(w.get("name", "")).startswith(TITLE_PREFIX)}
    tag_id = client.ensure_tag(TAG_NAME)

    created_ids: dict[str, str] = {}
    raw_items: dict[str, dict[str, Any]] = {}
    for token, fname in IMPORT_ORDER:
        item = json.loads((WORKFLOWS_DIR / fname).read_text(encoding="utf-8"))
        raw_items[token] = item
        tmp = json.loads(json.dumps(item))
        if isinstance(tmp.get("settings"), dict) and str(tmp["settings"].get("errorWorkflow", "")).startswith("__"):
            tmp["settings"].pop("errorWorkflow", None)
        wid, _ = client.upsert_workflow(tmp, existing.get(item["name"]), tag_id)
        created_ids[token] = wid
        print(f"[Pass 1] {item['name']} -> {wid}")

    replacements = {f"__REF_{tok}_ID__": wid for tok, wid in created_ids.items()}
    err_token, _ = IMPORT_ORDER[0]
    for token, _ in IMPORT_ORDER[1:]:
        tmp = replace_tokens(raw_items[token], replacements)
        if isinstance(tmp.get("settings"), dict):
            tmp["settings"].pop("errorWorkflow", None)
        wid, ver = client.upsert_workflow(tmp, created_ids[token], tag_id)
        has_sub = any(n.get("type") == "n8n-nodes-base.executeWorkflow" for n in tmp.get("nodes", []))
        if not has_sub:
            client.activate_workflow(wid, ver)

    err_linked = replace_tokens(raw_items[err_token], replacements)
    err_wid, err_ver = client.upsert_workflow(err_linked, created_ids[err_token], tag_id)
    client.activate_workflow(err_wid, err_ver)
    print(f"[Pass 2] Linked & Activated Error Handler: {err_linked['name']} ({err_wid})")

    for token, _ in IMPORT_ORDER[1:]:
        linked = replace_tokens(raw_items[token], replacements)
        wid, _ = client.upsert_workflow(linked, created_ids[token], tag_id)
        print(f"[Pass 2] Linked {linked['name']} ({wid})")

    print(f"\nDONE: {len(created_ids)} workflows imported & linked under tag '{TAG_NAME}'.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
