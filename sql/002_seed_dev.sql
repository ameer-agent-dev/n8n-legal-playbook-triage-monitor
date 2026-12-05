-- Local Development Seed Data (Regulated B2B Payments Vendor MSA/DPA Ledger)
INSERT INTO legal_ops.contracts
(contract_id, doc_sha256, vendor_name, contract_type, lifecycle_stage, annual_value_usd, renewal_date, notice_days, opt_out_deadline, extraction_confidence, review_status)
VALUES
('MSA-2025-001', 'sha256_msa_001', 'VaultCore Cloud HSM Inc.', 'MSA', 'executed', 285000.00, CURRENT_DATE + 75, 60, CURRENT_DATE + 25, 0.960, 'VERIFIED'),
('DPA-2025-002', 'sha256_dpa_002', 'StrataPay ACH Clearing LLC', 'DPA', 'executed', 190000.00, CURRENT_DATE + 110, 90, CURRENT_DATE + 45, 0.940, 'VERIFIED'),
('MSA-2025-003', 'sha256_msa_003', 'ApexKYC Identity Systems', 'MSA', 'executed', 118500.00, CURRENT_DATE + 95, 60, NULL, 0.710, 'ABSTAIN_HUMAN_REVIEW_REQUIRED')
ON CONFLICT (contract_id) DO NOTHING;
