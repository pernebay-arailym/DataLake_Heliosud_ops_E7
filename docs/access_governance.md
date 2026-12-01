# Access Governance & Role-Based Control (Task 3.10)

## 1. Core Governance Principles
Permissions are assigned to **groups/roles** rather than individual users wherever possible, follow **least privilege** (restricted to the zones and datasets needed for each role's tasks), and require **traceable updates**.

## 2. Role & Zone Permission Matrix

| Group / Role | `raw/` | `staging/` | `curated/` | `archive/` | Scope & GDPR Constraints |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`data_engineers`** | Read / Write (ingestion) | Read / Write (harmonization) | Read / Write (aggregation) | Read / Retention ops | Maintain pipelines and sorting/purge jobs; controlled access to `contracts` and `load_curves` |
| **`data_analysts_ml`** | No access | Selective read (no raw PII) | Read (`curated/`) | No access | Use standardized/aggregated datasets (`telemetry_hourly`, metrics); no direct raw PII access unless justified |
| **`grid_ops_maintenance`** | Read `telemetry` (diagnostics) | Read `telemetry` | Read `telemetry_hourly` & alerts | No access | Monitor inverters and maintenance alerts; no access to `contracts` |
| **`dpo_compliance`** | Audit read (justified) | Audit read (justified) | Audit read | Audit / compliance read | Oversee GDPR register, compliance checks, and purge verification |
| **`storage_admins`** | Admin / bucket health | Admin / bucket health | Admin / bucket health | Admin / lifecycle | Manage SeaweedFS/Docker infrastructure and storage lifecycle policies |

## 3. Access Rule Update Procedure
1. **Request & Justification:** Specify the target group, bucket/prefix, access level (`read`, `write`, `admin`), and operational/GDPR justification.
2. **Approval:** Obtain approval from the technical lead / Data Owner, plus Data Protection / GDPR approval whenever `contracts` or `load_curves` are involved.
3. **Enforcement & Review:** Apply the rule to the group policy, verify access behavior, and conduct periodic reviews (quarterly or upon role/project changes).