# LCFS Database Views - Dependency Documentation

## Overview

This document outlines the LCFS database views organized by their dependency levels. Views must be created in the specified order to avoid reference errors.

> **Note:** All compliance-report analytics views include `compliance_period_id` and `compliance_period` columns so Metabase dashboards can apply field filters consistently.

## Dependency Tree Structure

```
Level 1 (Base Tables Only)
├── v_compliance_report
├── vw_compliance_report_status_timeline
├── vw_transfer_base
├── vw_user_login_analytics_base
├── vw_transaction_base
├── vw_fuel_code_base
├── vw_compliance_reports_time_per_status
├── vw_notional_transfer_base
├── vw_fuels_other_use_base
├── vw_lcjfip_application_base
└── vw_lcjfip_purchase_detail_base

Level 2 (Depends on Level 1)
├── vw_compliance_report_analytics_base (depends on: v_compliance_report)
├── vw_compliance_report_status_medians (depends on: vw_compliance_report_status_timeline)
├── vw_compliance_report_flow_metrics (depends on: v_compliance_report, vw_compliance_report_status_timeline)
├── vw_compliance_report_throughput (depends on: vw_compliance_report_flow_metrics)
├── vw_compliance_report_wip_summary (depends on: v_compliance_report)
├── vw_compliance_report_service_levels (depends on: vw_compliance_report_flow_metrics)
├── vw_compliance_report_assignee_breakdown (depends on: v_compliance_report, vw_compliance_report_flow_metrics)
├── vw_compliance_report_queue_flow (depends on: vw_compliance_report_flow_metrics)
├── vw_bceid_daily_login_summary (depends on: vw_user_login_analytics_base)
├── vw_bceid_user_statistics (depends on: vw_user_login_analytics_base)
├── vw_login_failures_analysis (depends on: vw_user_login_analytics_base)
├── vw_compliance_report_base (depends on: vw_compliance_report_chained)
├── vw_fse_base (depends on: v_compliance_report)
├── vw_electricity_allocation_fse_match (depends on: v_compliance_report)
├── vw_allocation_agreement_duplicate_check (depends on: v_compliance_report)
└── vw_fse_duplicate_check (depends on: v_compliance_report)

Level 3 (Depends on Level 2)
├── vw_reports_waiting_review (depends on: vw_compliance_report_analytics_base)
├── vw_fuel_supply_analytics_base (depends on: vw_compliance_report_analytics_base)
├── vw_fuel_export_analytics_base (depends on: vw_compliance_report_analytics_base)
└── vw_allocation_agreement_base (depends on: vw_compliance_report_base)
```

## View Categories

### Core Compliance Views

-   **v_compliance_report**: Main compliance report listing with complex versioning logic
-   **vw_compliance_report_status_timeline**: Ordered lifecycle history with per-stage durations for reports not currently in Draft
-   **vw_compliance_report_analytics_base**: Analytics foundation for compliance reports
-   **vw_compliance_report_status_medians**: Median number of days spent in each status, filterable by period
-   **vw_compliance_report_flow_metrics**: Lead/cycle times with submission/final decision stamps by period
-   **vw_compliance_report_throughput**: Completed reports per month/quarter/year and compliance period
-   **vw_compliance_report_wip_summary**: Work-in-progress counts by current status and period
-   **vw_compliance_report_service_levels**: % completed within 60 days overall and by year per period
-   **vw_compliance_report_assignee_breakdown**: Assignment workload and average lead times per period
-   **vw_compliance_report_queue_flow**: Monthly submissions vs. completions trend per period
-   **vw_compliance_report_base**: Comprehensive view of the latest non-draft report per chain, with summary and transaction data
-   **vw_reports_waiting_review**: Reports pending review with timing metrics
-   **vw_compliance_reports_time_per_status**: Process timing analysis for reports not currently in Draft
-   **vw_compliance_report_versions**: Submitted, non-draft report versions
-   **vw_compliance_report_wip_summary**: Work-in-progress counts excluding Draft reports

### Fuel Code & Compliance schedule data Views

-   **vw_fuel_supply_base**: Clean fuel supply data (latest versions only)
-   **vw_fuel_supply_analytics_base**: Analytics-ready fuel supply with metadata, using the latest applicable non-draft report action per line; deleted lines are excluded and `co_processed` comes from `fuel_code.co_processed` (null defaults to `No`, matching Portal behavior)
-   **vw_fuel_export_analytics_base**: Fuel export data for analytics, with the latest action selected before deleted rows are excluded
-   **vw_fuel_code_base**: Comprehensive fuel code information
-   **vw_fuels_other_use_base**: Non-standard fuel usage tracking, excluding deleted latest rows and Draft reports
-   **vw_fse_base**: Final Supply Equipment reporting
-   **vw_allocation_agreement_base**: Latest non-deleted allocation agreements for eligible reports
-   **vw_allocation_agreement_extended_base**: Allocation agreement details excluding deleted rows and reports currently in Draft
-   **vw_notional_transfer_base**: Notional transfer tracking

### User & System Analytics Views

-   **vw_user_login_analytics_base**: Foundation for login analysis
-   **vw_bceid_daily_login_summary**: Daily BCeID login metrics
-   **vw_bceid_user_statistics**: Individual user behavior analysis
-   **vw_login_failures_analysis**: Login failure pattern analysis

### LCJFIP Views

Both views exclude Draft applications and leave out contact details. Timestamps are in Pacific time. See the wiki page `ERD-LCJFIP-Domain.md` for the data model.

-   **vw_lcjfip_application_base**: One row per LCJFIP application, with purchase totals, incentive amounts split into CAD and credits, and the maximum rate by carbon intensity band
-   **vw_lcjfip_purchase_detail_base**: One row per LCJF purchase detail, with feedstocks listed in one column (grouping volume by feedstock double counts blended purchases)

### Utility Views

-   **vw_transfer_base**: Recorded transfers with calculated values
-   **vw_transaction_base**: Active transactions (excludes released)
-   **vw_electricity_allocation_fse_match**: Electricity allocation matching
-   **vw_allocation_agreement_duplicate_check**: Identifies duplicate allocations
-   **vw_fse_duplicate_check**: Identifies duplicate equipment records

## Key Dependencies

### Critical Path

1. `v_compliance_report` → `vw_compliance_report_analytics_base` → analytics views
2. `vw_user_login_analytics_base` → login analysis views
3. Base fuel/supply views → analytics fuel views

### Common Patterns

-   Most analytics views depend on their respective base views
-   Duplicate check views depend on `v_compliance_report` for report filtering
-   Time-based analysis views typically depend on base data views

## Execution Notes

-   All views grant SELECT permissions to `basic_lcfs_reporting_role`
-   Report-detail views granted to the reporting role exclude reports whose current status is Draft. Lifecycle metrics may still include a historical Draft transition for a report that has since advanced to a non-draft status.
-   Versioned fuel-supply, fuel-export, and allocation-agreement views select the latest eligible schedule action per `group_uuid` before excluding `DELETE`, so deleted lines cannot reappear from an older report version.
-   Views use `CASCADE` drops to handle dependencies automatically
-   Index creation statements are included for performance optimization
-   Complex versioning logic is centralized in base views and reused by dependent views

Alembic excludes the ORM mapping for `mv_credit_ledger`, which represents a
materialized view rather than a table. It also excludes the three
`idx_allocation_agreement_addr_norm`, `idx_fse_full_address_norm`, and
`idx_fse_organization_name_norm` indexes when reflected without matching ORM
metadata: their definitions are maintained in `metabase.sql`. SQL-owned
rollback snapshots (`charging_equipment_snapshot_c7e4d9a1b2f6` and
`organization_company_overview_backup`) and raw-SQL operational tables
(`fse_reporting_mv_refresh_state` and `scheduled_job_lease`) are likewise
excluded when they have no ORM mapping. Review their migration and SQL
definitions and compare database catalogs separately; autogenerate does not
verify these objects.

`location` has an inert ORM declaration matching its original migration. It
has no runtime consumer, so the model only prevents autogenerate from treating
an existing approved table as pending removal.

The unused `usertypeenum` is the exact legacy enum excluded from enum
autogeneration. Migration `594e7a7af9f1` removed its five column uses while
leaving the type in existing databases; no ORM column or runtime reference
uses it. Other enums remain fully compared.

The ORM-only `charging_site_id` index declaration is absent from current
metadata because revision `84d7cf6d1940` dropped the historical database
index `idx_charging_equipment_charging_site_id`. This is metadata convergence
with the existing database, not removal of an index from an existing database.

### DA/EOC submission reporting

`da_eoc_submission` is independent of IA, DA and evidence-submission workflow
statuses. Join submission `designated_action_id` to `designated_action`, then
`initiative_agreement_id` to `initiative_agreement`: one IA has many concrete
DA version rows, and one DA row has many submissions. The IA is deliberately
derived through the DA, so mismatched IA/DA pairs cannot be stored. Change
orders do not copy DA rows (see below), so a submission's DA row is the action's
current row; `group_uuid` still groups any version rows written before #5555.
Join `organization_id` to `organization`. Audit usernames `create_user` and
`update_user` can be joined to `user_profile.keycloak_username`; history actors
join by `user_profile_id` (nullable for system events).

Attachments are many-to-many through `da_eoc_submission_document_association`
to `document`. History is one-to-many through `da_eoc_submission_history`.
Aggregate attachments and history separately before joining when counting
submissions to avoid multiplying rows. A submission deletion cascades only its
association rows; referenced documents remain. DA, organization, document and
history foreign keys restrict deletion while referenced. Content snapshots are
supported by the history table. Internal review state is
recorded only by `SUB_STATUS_CHANGE` events: `Assigned`, `Under Review` or
`Information requested`; a NULL value explicitly clears it. To determine the
current state, select the latest such event by descending
`da_eoc_submission_history_id`, including NULL values. Other events do not
change the state. Writers must lock the parent submission row before recording
transitions, including the clear when leaving Submitted, and commit the status
and history together; otherwise concurrent transactions can invert event order.
The future workflow must enforce this protocol and append-only history.

Metabase metadata sync, relationships, visibility, and reporting access require
follow-up in the target instance. Review the reporting policy before granting
access to submission content, draft records, internal sub-statuses, and history.
Existing default privileges may grant the reporting role SELECT on new base
tables; verify effective privileges in each deployment. Some existing related
tables may not be accessible to that role, so verify the documented joins with
the actual reporting account. No Metabase configuration is changed here.

### Initiative agreement change orders (#5555)

A change order amends an Underway IA package without copying it. The live rows
of `initiative_agreement`, `initiative_agreement_note`, `designated_action` and
`evidence_requirement` keep their ids and always hold the **current accepted**
values, so the IA → DA → EOC joins report one row per record and never count
history as separate packages. No SQL view or materialized view reads these
tables today; the transaction views read legacy award rows only (agreement rows
have a NULL `current_status_id` and drop out of their inner join).

Filters for the current accepted package:

-   `designated_action`: `action_type <> 'DELETE' AND pending_change_order_id IS NULL`
-   `evidence_requirement`: `is_active AND pending_change_order_id IS NULL`
-   `initiative_agreement_note`: `is_active AND pending_change_order_id IS NULL`

`pending_change_order_id` marks a record an unaccepted change order added; it is
NULL for every accepted record. Lifecycle status `Change order draft` means the
package is in effect with changes being prepared: count it with `Underway`.

History lives in `initiative_agreement_version`, `initiative_agreement_note_version`,
`designated_action_version` and `evidence_requirement_version`, one row per
version of a record a change order touched (unchanged records have none). Join
each on its record id (`initiative_agreement_id`, `initiative_agreement_note_id`,
`designated_action_id`, `evidence_requirement_id`). Version 0 with a NULL
`change_order_id` is the record before its first change order; other rows join
`change_order_id` to `initiative_agreement_change_order`. A version is in effect
when its change order is NULL or `Accepted`; the highest such version is
current, a `Draft` change order's row is pending, and a `Discarded` change
order leaves no rows. Pick one version per record before joining a version
table to anything else, or rows multiply.

`initiative_agreement_change_order` holds one row per change order: `status`
(`Draft`, `Accepted`, `Discarded`), `accepted_date` (the effective date the
Director entered), `accepted_at` (when it was recorded) and the accepting user
(`accepted_by_user_id`, `accepted_by_display_name`). Report on `accepted_date`
for when a change took effect. All five tables carry the audit trigger.

