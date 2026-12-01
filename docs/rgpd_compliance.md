# GDPR Processing Register & Data Sorting/Purging Procedures (Task 3.9)

## 1. Personal Data Processing Register

| Dataset / Processing Activity | Data Covered | Purpose & Legal Basis | Storage Zones | Retention Horizon & Exit Rule |
| :--- | :--- | :--- | :--- | :--- |
| **Household Load Curves** (`load_curves`) | Meter/household ID, timestamp (30-min intervals), consumption & self-production (Wh); reveals occupancy and lifestyle patterns | Energy monitoring & grid balancing; contract execution / legitimate interest with safeguards | `raw/`, `staging/`, `curated/` (SeaweedFS) | **6 months** active horizon, then archive/purge per retention policy |
| **Household Contracts** (`contracts`) | Contract ID, client ID, installation & self-consumption metadata | Contract administration & billing; contract execution / legal obligation | `raw/`, `staging/` (restricted access) | **Until contract ends** (subject to legal/compliance rules), then purge/archive |
| **Inverter Telemetry** (`telemetry`) | Inverter/site ID, power, voltage, temperature, fault codes (equipment operational data) | Plant supervision & predictive maintenance | `raw/`, `staging/`, `curated/` | **13 months** (1 full seasonal year + 1-month buffer for seasonal comparison) |
| **Weather Data** (`weather`) | Site ID, irradiance, cloud cover, ambient temperature (environmental data) | Solar production forecasting | `raw/`, `staging/` | **13 months** (aligned with inverter telemetry window) |

## 2. GDPR Sorting, Minimization & Purging Procedures

1. **Isolation of Personal & Behavioral Data:**
   - Keep `load_curves` and `contracts` in dedicated prefixes (`load_curves/`, `contracts/`) rather than mixing them with raw inverter telemetry.
   - Restrict joining subscriber/contract identifiers with household load curves to approved workflows only.
2. **Sorting & Granularity Reduction (Daily / Monthly Cadence):**
   - **Daily:** Validate schemas, reject malformed or out-of-scope rows, and write Hive partitions (`year=YYYY/month=MM/day=DD/`).
   - **Monthly:** Identify partitions older than the active retention window (such as 30-minute `load_curves` past 6 months) or ended contracts eligible for archival or deletion.
3. **Purge & Data Subject Rights (Erasure / Rectification):**
   - Delete or anonymize targeted records upon a valid data-subject request or when retention expires, log the operation (date, scope, operator/job, reason), and verify no residual copies remain in active zones.