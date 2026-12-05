-- On-Premise Legal Operations & Regulatory Drift Schema
CREATE SCHEMA IF NOT EXISTS legal_ops;

CREATE TABLE IF NOT EXISTS legal_ops.contracts (
    contract_id           TEXT PRIMARY KEY,
    doc_sha256            TEXT UNIQUE NOT NULL,
    vendor_name           TEXT NOT NULL,
    contract_type         TEXT NOT NULL CHECK (contract_type IN ('MSA', 'DPA', 'SOW', 'ORDER_FORM')),
    lifecycle_stage       TEXT NOT NULL CHECK (lifecycle_stage IN ('draft', 'executed')),
    annual_value_usd      NUMERIC(12,2) NOT NULL DEFAULT 0,
    renewal_date          DATE,
    notice_days           INT,
    opt_out_deadline      DATE,
    extraction_confidence NUMERIC(4,3) NOT NULL DEFAULT 0,
    review_status         TEXT NOT NULL CHECK (review_status IN ('VERIFIED', 'ABSTAIN_HUMAN_REVIEW_REQUIRED')),
    archive_uri           TEXT,
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS legal_ops.clause_triage_findings (
    finding_id            BIGSERIAL PRIMARY KEY,
    contract_id           TEXT NOT NULL REFERENCES legal_ops.contracts(contract_id),
    clause_type           TEXT NOT NULL,
    page_section_citation TEXT NOT NULL,
    severity              INT NOT NULL CHECK (severity BETWEEN 1 AND 5),
    confidence            NUMERIC(4,3) NOT NULL,
    abstain_flag          BOOLEAN NOT NULL DEFAULT FALSE,
    conditional_triggers  TEXT[] NOT NULL DEFAULT '{}',
    delta_summary         TEXT NOT NULL,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS legal_ops.renewal_alerts_sent (
    contract_id           TEXT NOT NULL,
    tier_window           TEXT NOT NULL CHECK (tier_window IN ('90_BD', '60_BD', '30_BD', 'UNVERIFIED_ABSTAIN')),
    sent_at               TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (contract_id, tier_window)
);

CREATE TABLE IF NOT EXISTS legal_ops.regulatory_drift_log (
    document_number       TEXT PRIMARY KEY,
    agency                TEXT NOT NULL,
    title                 TEXT NOT NULL,
    publication_date      DATE NOT NULL,
    impacted_contract_ids TEXT[] NOT NULL DEFAULT '{}',
    max_similarity        NUMERIC(4,3) NOT NULL DEFAULT 0,
    processed_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS legal_ops.workflow_dead_letters (
    dlq_id                BIGSERIAL PRIMARY KEY,
    workflow_name         TEXT NOT NULL,
    execution_id          TEXT,
    failed_node           TEXT,
    redacted_error        TEXT NOT NULL,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
