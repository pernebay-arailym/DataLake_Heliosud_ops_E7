# Data Lifecycle & Retention Policy (Task 3.7)

## Obsolescence & Archiving Principle
Data becomes obsolete when it is no longer needed for active operational, analytical, or forecasting workloads, and is moved to `archive/` or purged according to retention rules, privacy constraints (GDPR), and contract lifecycle.

| Dataset | Retention Horizon | Lifecycle / Governance Rationale |
| :--- | :--- | :--- |
| **Inverter Telemetry** | 13 months | 1 full seasonal year + 1-month buffer for year-over-year seasonal comparison |
| **Household Load Curves** | 6 months | 30-minute granularity for recent usage analysis; personal/behavioral data (GDPR) |
| **Weather Data** | 13 months | Matches inverter telemetry horizon to support forecasting models |
| **Intervention Reports** | 3 years | Historical maintenance and field intervention tracking |
| **Household Contracts** | Until contract end | Active while contract is in force; governed by contractual/legal rules rather than fixed age |
| **Site & Inverter Reference** | N/A (versioned replacement) | Overwritten/versioned on master data updates rather than expiring by age |