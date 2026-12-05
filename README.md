# On-Premise Legal Playbook Triage & Regulatory Drift Monitor

> Production-ready, 100% on-premise 7-workflow n8n architecture for regulated B2B organizations (~194 vendor MSAs/DPAs) — eliminating missed auto-renewal opt-outs, automating first-pass playbook diff triage without autonomous redlining, and monitoring Federal Register drift at $0/month licensing.

---

## Operational Problem

Regulated B2B payments and financial-technology legal teams managing ~200 vendor MSAs and DPAs ($9M+ annual spend) face strict CISO prohibitions against cloud CLMs and General Counsel prohibitions against autonomous AI redlining. Manual tracking results in **$118,500/year** in missed 60–90-day auto-renewal opt-outs (often buried behind `'notwithstanding'` or `'Exhibit'` cross-references), **520 hours/year** of repetitive first-pass clause triage, and unmapped FinCEN/CFPB/FTC/Treasury regulatory drift.

---

## Architecture & Business Impact

| Operational Dimension | Baseline Bottleneck | Self-Hosted Automated Outcome ($0/mo) |
| :--- | :--- | :--- |
| **Missed Auto-Renewal Opt-Outs** | $118,500/yr unwanted vendor contract renewals | US Federal Holiday business-day opt-out calc + 90/60/30 BD sentinel |
| **Manual First-Pass Clause Triage** | 520 hrs/yr internal counsel review overhead | Qdrant Playbook RAG delta classification + Gotenberg Attorney Sign-Off Dossier |
| **Regulatory Drift Exposure** | Manual tracking of FinCEN/CFPB/FTC/Treasury updates | Paginated Federal Register API + Qdrant `>= 0.74` contract matching |
| **Cloud CLM & RegTech Licensing** | $45K–$90K/yr prohibited by CISO | **$0/month** (100% on-prem n8n + Postgres 16 + Qdrant + Ollama + Gotenberg) |

Sanitized for open-source release with local Docker development fixtures. Document intake deduplicates via SHA-256, preserves `[Page | Section]` markers, extracts metadata via on-premise Ollama (8B–14B), computes US federal holiday business-day opt-out deadlines, and stamps `ABSTAIN_HUMAN_REVIEW_REQUIRED` whenever confidence `< 0.85` or conditional keywords (`notwithstanding`, `subject to`, `Exhibit`, `Schedule`) appear. Playbook diff triage performs **delta classification ONLY (zero autonomous drafting/redlining)** against Qdrant `legal_playbook` and compiles a Gotenberg PDF dossier with a mandatory Attorney Sign-Off Checklist. The notification adapter enforces a hard `ALLOWED_INTERNAL_DOMAIN` firewall so external vendors can never be emailed automatically.

---

## Architecture Cascade Map

![Architecture Cascade Map](./assets/cascade-map.png)

*Editable Excalidraw source: [`excalidraw/cascade-map.excalidraw`](./excalidraw/cascade-map.excalidraw) | High-DPI export: [`excalidraw/cascade-map.png`](./excalidraw/cascade-map.png)*

---

## Enterprise Integration Adapters

Every external enterprise tool is isolated behind a clean 1-node adapter boundary so the entire stack runs end-to-end locally with Docker development services and deploys to production enterprise platforms with zero downstream refactoring:

| Integration Layer | Local Dev Adapter ($0/mo) | 1-Node Production Enterprise Swap | Architectural Guarantee |
| :--- | :--- | :--- | :--- |
| Contract Ingress & Archive | **Paperless-ngx / MinIO** S3 API | **Microsoft SharePoint** Trigger & Upload | Canonical document envelope & PDF archive unchanged |
| Internal Counsel Notifications | **Local Staging Sink / Mailpit** SMTP | **MS Teams / M365 Outlook** | Hard internal-domain firewall remains enforced |
| On-Premise Legal Inference | Local **Ollama** (`qwen2.5:14b` + `nomic-embed-text`) | On-prem **vLLM / Enterprise Ollama** | Production contracts never leave private infrastructure |

---

## Workflow Breakdown & Live Canvas Views (7 Workflows)

### `Legal Ops: Contract Ingress & Archive Adapter`

- **Workflow File:** [`workflows/01_contract_ingress_archive_adapter.json`](./workflows/01_contract_ingress_archive_adapter.json)
- **Responsibility:** 1-Node Swappable Document Adapter (Paperless-ngx/MinIO <-> SharePoint) handling contract ingress and Gotenberg dossier archiving.
- **Structure:** 7 operational nodes + 4 structured canvas notes (`executionOrder: v1`)

![Legal Ops: Contract Ingress & Archive Adapter](./assets/01_contract_ingress_archive_adapter.png)
### `Legal Ops: Internal Counsel Notification Adapter`

- **Workflow File:** [`workflows/02_internal_counsel_alert_adapter.json`](./workflows/02_internal_counsel_alert_adapter.json)
- **Responsibility:** 1-Node Swappable Notification Adapter (Local Sink/Mailpit <-> MS Teams/Outlook) with HARD internal-domain firewall blocking external vendor emails.
- **Structure:** 6 operational nodes + 4 structured canvas notes (`executionOrder: v1`)

![Legal Ops: Internal Counsel Notification Adapter](./assets/02_internal_counsel_alert_adapter.png)
### `Legal Ops: Contract Intake & Metadata Capture`

- **Workflow File:** [`workflows/03_contract_intake_metadata_capture.json`](./workflows/03_contract_intake_metadata_capture.json)
- **Responsibility:** SHA-256 dedupe -> Extract text with page markers -> Local Ollama 8B-14B metadata extraction -> US federal holiday business-day opt-out calculator -> ABSTAIN gate -> draft->Playbook Triage or executed->Qdrant.
- **Structure:** 17 operational nodes + 5 structured canvas notes (`executionOrder: v1`)

![Legal Ops: Contract Intake & Metadata Capture](./assets/03_contract_intake_metadata_capture.png)
### `Legal Ops: Playbook Diff Triage & PDF Dossier`

- **Workflow File:** [`workflows/04_playbook_diff_triage_dossier.json`](./workflows/04_playbook_diff_triage_dossier.json)
- **Responsibility:** Page/section chunker + conditional keyword scanner -> SplitInBatches(10) -> Ollama embed + Qdrant legal_playbook -> Delta Classification ONLY (ZERO redlining) -> Gotenberg Attorney Dossier -> Archive & Counsel Alert.
- **Structure:** 17 operational nodes + 5 structured canvas notes (`executionOrder: v1`)

![Legal Ops: Playbook Diff Triage & PDF Dossier](./assets/04_playbook_diff_triage_dossier.png)
### `Legal Ops: Auto-Renewal Opt-Out Sentinel`

- **Workflow File:** [`workflows/05_auto_renewal_opt_out_sentinel.json`](./workflows/05_auto_renewal_opt_out_sentinel.json)
- **Responsibility:** Weekday 07:30 CT sentinel querying 90/60/30 business-day opt-out deadlines & ABSTAIN contracts with idempotent renewal_alerts_sent logging.
- **Structure:** 6 operational nodes + 3 structured canvas notes (`executionOrder: v1`)

![Legal Ops: Auto-Renewal Opt-Out Sentinel](./assets/05_auto_renewal_opt_out_sentinel.png)
### `Legal Ops: Federal Register Regulatory Drift Monitor`

- **Workflow File:** [`workflows/06_federal_register_drift_monitor.json`](./workflows/06_federal_register_drift_monitor.json)
- **Responsibility:** Weekday 06:00 CT polls Federal Register API (FinCEN/CFPB/FTC/Treasury) with native next_page_url pagination -> Remove Duplicates -> Qdrant executed_contracts >=0.74 -> compliance digest.
- **Structure:** 11 operational nodes + 4 structured canvas notes (`executionOrder: v1`)

![Legal Ops: Federal Register Regulatory Drift Monitor](./assets/06_federal_register_drift_monitor.png)
### `Legal Ops: Error Handler & Redacted Audit DLQ`

- **Workflow File:** [`workflows/07_legal_error_redacted_audit_dlq.json`](./workflows/07_legal_error_redacted_audit_dlq.json)
- **Responsibility:** Strips raw contract text from error payloads before logging to legal_ops.workflow_dead_letters and escalating P1/P2 via Internal Counsel Notification Adapter.
- **Structure:** 4 operational nodes + 3 structured canvas notes (`executionOrder: v1`)

![Legal Ops: Error Handler & Redacted Audit DLQ](./assets/07_legal_error_redacted_audit_dlq.png)


---

## Local Deployment & Dev Fixtures

### 1. Start Self-Hosted Docker Stack
```bash
cp docker/.env.example docker/.env
docker compose -f docker/docker-compose.yml up -d
```
PostgreSQL automatically initializes [`sql/001_schema.sql`](./sql/001_schema.sql) and loads local development records from [`sql/002_seed_dev.sql`](./sql/002_seed_dev.sql).

### 2. Import & Link All 7 Workflows into n8n
```bash
# Supports N8N_API_KEY, N8N_SESSION_COOKIE, or self-hosted N8N_UI_EMAIL + N8N_UI_PASSWORD
python3 scripts/import_and_link.py
```
`scripts/import_and_link.py` is strictly non-destructive and idempotent: it creates or updates only workflows belonging to this architecture, publishes the shared Error Handler first, wires every `Execute Workflow` and `settings.errorWorkflow` ID in two passes, and leaves all other workflows untouched.

### 3. Local Development Fixtures (Happy Path & Edge Cases)
- [`fixtures/blocked_external_email_test.json`](./fixtures/blocked_external_email_test.json)
- [`fixtures/msa_draft_buried_conditional.json`](./fixtures/msa_draft_buried_conditional.json)
- [`fixtures/sample_msa_draft_MSA-DRAFT-2025-88.pdf`](./fixtures/sample_msa_draft_MSA-DRAFT-2025-88.pdf)

---

## Operational Assumptions

- Optional cloud Gemini branch inside Contract Intake is strictly gated behind `IF is_dev_fixture === true` for local development fixtures; production contracts execute 100% on-premise via Ollama.
- Playbook Diff Triage is strictly read-only delta classification; attorneys perform all redlining and external negotiation.
- The shared Error Handler deterministically strips raw contract text before writing to `legal_ops.workflow_dead_letters`.

---

*Self-hosted n8n production architecture by [`github.com/ameer-agent-dev`](https://github.com/ameer-agent-dev).*
