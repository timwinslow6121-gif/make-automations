"""Builds the Make.com blueprint for "Founders — Plan Summary & Q1 Pipeline".

Usage: python3 build_blueprint.py <sheets_conn_id> <brevo_conn_id> <spreadsheet_id> > blueprint.json

Column order for each Google Sheet tab is defined below and must match the
header rows written to the spreadsheet (see handoff.md section 3).
"""
import json
import sys

HOOK_ID = 3140924            # "Founders Wrap-Up Webhook"
DATASTORE_ID = 217879        # "wrapup_submissions" duplicate guard
QUO_CONN_ID = 11580929       # "Timothy's Quo connection"
QUO_FROM = "PNrMwaLS7w"      # Tim Winslow, (704) 935-4796. Do NOT change to a shared/agency line.
SENDER_EMAIL = "tim@foundersinsuranceagency.com"

MASTER_COLUMNS = (
    "meta_submission_id,meta_quo_call_id,meta_timestamp,meta_appointment_date,meta_location,meta_county,meta_state,"
    "meta_delivery_pref,meta_agent_name,client_first_name,client_last_name,client_full_name,client_phone_e164,"
    "client_email,household_party_type,household_group_id,household_spouse_name,household_is_primary_dm,"
    "household_rep_name,household_rep_relationship,household_rep_phone_e164,household_rep_email,"
    "household_recap_recipient,household_cms_authority_internal,current_enrollment_context,current_plan_type,"
    "current_carrier,current_plan_name,current_pdp_name,current_secondary_coverage_csv,current_coverage_notes,"
    "compliance_under_65,compliance_sms_consent,compliance_tpmo_in_sms,compliance_tpmo_source,"
    "compliance_tpmo_org_count,compliance_tpmo_product_count,compliance_sar_gi_medigap_offered,"
    "compliance_t65_part_b_effective,compliance_t65_medigap_oep_ends,compliance_t65_creditable_drug,"
    "compliance_t65_cancel_prior_reminder_sent,compliance_va_fills_outside_rx,compliance_tfl_coordination_reviewed,"
    "compliance_retiree_plan_impact_verified,compliance_medicaid_lis_level,compliance_m3p_discussed,"
    "compliance_m3p_note_included,discovery_stage_a_triggers_internal,discovery_stage_a_notes_internal,"
    "discovery_priorities_formatted,discovery_deal_breakers,discovery_stage_d_openness_internal,"
    "decision_plans_passed_on_text,decision_outcome,decision_selected_plan_type,decision_plan_selected,"
    "decision_selected_moop_internal,decision_retention_anoc_reviewed,decision_retention_doctors_confirmed,"
    "decision_retention_pharmacy_confirmed,decision_tradeoffs_next_steps,pipeline_free_pdp_opportunity,"
    "pipeline_medigap_aor_status,pipeline_medigap_carrier,pipeline_medigap_letter,pipeline_medigap_approx_rate,"
    "pipeline_medigap_uw_status,pipeline_medigap_uw_note,pipeline_medigap_callback_month,"
    "pipeline_do_not_repitch_medigap,pipeline_medigap_dvh_interest,pipeline_hip_applicable,"
    "pipeline_hip_high_exposure,pipeline_hip_pitch_status,pipeline_hip_carrier,pipeline_hip_daily_benefit,"
    "pipeline_hip_riders_csv,pipeline_hip_effective_date,pipeline_hip_decline_reasons_csv,"
    "pipeline_hip_existing_carrier,pipeline_hip_interest_note,pipeline_hip_followup_month,pipeline_anc_dvh_status,"
    "pipeline_anc_cancer_status,pipeline_anc_life_status,pipeline_q1_followup_needed,pipeline_q1_tasks_csv,"
    "dispatch_sms_body,dispatch_email_subject,dispatch_email_body_text,"
    # Appended 2026-12-03 (column CN) so existing columns keep their positions.
    "client_intake_url,"
    # Appended 2026-12-03 (columns CO, CP).
    "next_steps_text,decision_coverage_start"
).split(",")

Q1_COLUMNS = (
    "meta_submission_id,meta_appointment_date,meta_location,meta_county,client_full_name,client_phone_e164,"
    "client_email,household_party_type,household_rep_name,household_rep_phone_e164,pipeline_q1_tasks_csv,"
    "pipeline_free_pdp_opportunity,pipeline_medigap_carrier,pipeline_medigap_letter,pipeline_medigap_approx_rate,"
    "pipeline_medigap_uw_status,pipeline_medigap_uw_note,pipeline_medigap_callback_month,"
    "pipeline_medigap_dvh_interest,pipeline_hip_high_exposure,decision_selected_moop_internal,"
    "pipeline_hip_pitch_status,pipeline_hip_followup_month,pipeline_hip_interest_note,pipeline_anc_dvh_status,"
    "pipeline_anc_cancer_status,pipeline_anc_life_status,q1_outreach_status"
).split(",")

DISPATCH_COLUMNS = "meta_submission_id,logged_at,channel,recipient,status,provider_message_id,error_message".split(",")


def col_range(n):
    """Smallest Make column-range option that fits n columns."""
    for rng, width in (("A1:Z1", 26), ("A1:BZ1", 78), ("A1:CZ1", 104), ("A1:DZ1", 130)):
        if n <= width:
            return rng
    raise ValueError(n)


def sheet_row(mod_id, conn, spreadsheet_id, sheet, values, filt=None):
    m = {
        "id": mod_id,
        "module": "google-sheets:addRow",
        "version": 2,
        "parameters": {"__IMTCONN__": conn},
        "mapper": {
            "mode": "map",
            "insertUnformatted": False,
            "valueInputOption": "RAW",
            "spreadsheetId": spreadsheet_id,
            "sheetId": sheet,
            "tableFirstRow": col_range(len(values)),
            "values": {str(i): v for i, v in enumerate(values)},
        },
        "metadata": {"designer": {"x": 0, "y": 0}},
    }
    if filt:
        m["filter"] = filt
    return m


def build(sheets_conn, brevo_conn, spreadsheet_id):
    master_vals = ["{{1.%s}}" % c for c in MASTER_COLUMNS]
    q1_vals = ["Pending" if c == "q1_outreach_status" else "{{1.%s}}" % c for c in Q1_COLUMNS]

    def dispatch_vals(channel, recipient, status, msg_id, err):
        return ["{{1.meta_submission_id}}", "{{now}}", channel, recipient, status, msg_id, err]

    flow = [
        {
            "id": 1,
            "module": "gateway:CustomWebHook",
            "version": 1,
            "parameters": {"hook": HOOK_ID, "maxResults": 1},
            "mapper": {},
            "metadata": {"designer": {"x": 0, "y": 0}},
        },
        {
            "id": 2,
            "module": "datastore:ExistRecord",
            "version": 1,
            "parameters": {"datastore": DATASTORE_ID},
            "mapper": {"key": "{{1.meta_submission_id}}"},
            "filter": {
                "name": "Ignore Test Pings",
                "conditions": [[{"a": "{{1.meta_timestamp}}", "o": "exist"},
                                {"a": "{{1.meta_submission_id}}", "o": "exist"}]],
            },
            "metadata": {"designer": {"x": 300, "y": 0}},
        },
        sheet_row(3, sheets_conn, spreadsheet_id, "AEP_Meeting_Summaries", master_vals, {
            "name": "Ignore Duplicate Retries",
            "conditions": [[{"a": "{{2.exist}}", "o": "boolean:equal", "b": "false"}]],
        }),
        {
            "id": 4,
            "module": "datastore:AddRecord",
            "version": 1,
            "parameters": {"datastore": DATASTORE_ID},
            "mapper": {"key": "{{1.meta_submission_id}}", "overwrite": False, "data": {"received_at": "{{now}}"}},
            "metadata": {"designer": {"x": 900, "y": 0}},
        },
        {
            "id": 5,
            "module": "builtin:BasicRouter",
            "version": 1,
            "mapper": None,
            "metadata": {"designer": {"x": 1200, "y": 0}},
            "routes": [
                # Branch A: Q1 cross-sell queue
                {"flow": [
                    sheet_row(10, sheets_conn, spreadsheet_id, "Q1_CrossSell_Queue", q1_vals, {
                        "name": "Q1 Cross-Sell Needed",
                        "conditions": [[{"a": "{{1.pipeline_q1_followup_needed}}", "o": "boolean:equal", "b": "true"}]],
                    }),
                ]},
                # Branch B: Quo SMS from Tim's own line only
                {"flow": [
                    {
                        "id": 20,
                        "module": "builtin:BasicFeeder",
                        "version": 1,
                        "mapper": {"array": "{{1.household_sms_targets}}"},
                        "filter": {
                            "name": "Send Quo SMS",
                            "conditions": [[
                                {"a": "{{1.meta_delivery_pref}}", "o": "text:contain:ci", "b": "SMS"},
                                {"a": "{{length(1.household_sms_targets)}}", "o": "number:greater", "b": "0"},
                                {"a": "{{1.compliance_sms_consent}}", "o": "boolean:equal", "b": "true"},
                            ]],
                        },
                        "metadata": {"designer": {"x": 1500, "y": 0}},
                    },
                    {
                        "id": 21,
                        "module": "open-phone:sendATextMessageSms",
                        "version": 1,
                        "parameters": {"__IMTCONN__": QUO_CONN_ID},
                        "mapper": {
                            "content": "{{1.dispatch_sms_body}}",
                            "from": QUO_FROM,
                            "to": ["{{20.value}}"],
                            # setInboxStatus deliberately omitted: Quo rejects "" with
                            # "[400] /setInboxStatus: must be equal to one of the allowed values".
                        },
                        "metadata": {"designer": {"x": 1800, "y": 0}},
                        "onerror": [
                            sheet_row(23, sheets_conn, spreadsheet_id, "Dispatch_Log",
                                      dispatch_vals("SMS", "{{20.value}}", "failed", "", "{{21.error.message}}")),
                            {"id": 24, "module": "builtin:Ignore", "version": 1, "mapper": None,
                             "metadata": {"designer": {"x": 2100, "y": 300}}},
                        ],
                    },
                    sheet_row(22, sheets_conn, spreadsheet_id, "Dispatch_Log",
                              dispatch_vals("SMS", "{{20.value}}", "sent", "{{ifempty(21.data.id; 21.id)}}", "")),
                ]},
                # Branch C: Brevo email
                {"flow": [
                    {
                        "id": 30,
                        "module": "builtin:BasicFeeder",
                        "version": 1,
                        "mapper": {"array": "{{1.household_email_targets}}"},
                        "filter": {
                            "name": "Send Brevo Email",
                            "conditions": [[
                                {"a": "{{1.meta_delivery_pref}}", "o": "text:contain:ci", "b": "Email"},
                                {"a": "{{length(1.household_email_targets)}}", "o": "number:greater", "b": "0"},
                            ]],
                        },
                        "metadata": {"designer": {"x": 1500, "y": 300}},
                    },
                    {
                        "id": 31,
                        "module": "sendinblue:SendEmail",
                        "version": 2,
                        "parameters": {"__IMTCONN__": brevo_conn},
                        "mapper": {
                            "to": [{"email": "{{30.value}}"}],
                            "subject": "{{1.dispatch_email_subject}}",
                            "htmlContent": "{{1.dispatch_email_body_html}}",
                            "textContent": "{{1.dispatch_email_body_text}}",
                            "sender": {"name": "{{1.meta_agent_name}} - {{1.meta_agency_name}}", "email": SENDER_EMAIL},
                            "replyTo": {"name": "{{1.meta_agent_name}}", "email": SENDER_EMAIL},
                        },
                        "metadata": {"designer": {"x": 1800, "y": 300}},
                        "onerror": [
                            sheet_row(33, sheets_conn, spreadsheet_id, "Dispatch_Log",
                                      dispatch_vals("Email", "{{30.value}}", "failed", "", "{{31.error.message}}")),
                            {"id": 34, "module": "builtin:Ignore", "version": 1, "mapper": None,
                             "metadata": {"designer": {"x": 2100, "y": 600}}},
                        ],
                    },
                    sheet_row(32, sheets_conn, spreadsheet_id, "Dispatch_Log",
                              dispatch_vals("Email", "{{30.value}}", "sent", "{{31.messageId}}", "")),
                ]},
            ],
        },
    ]
    return {
        "name": "Founders — Plan Summary & Q1 Pipeline",
        "flow": flow,
        "metadata": {
            "version": 1,
            "scenario": {
                "roundtrips": 1, "maxErrors": 3, "autoCommit": True, "autoCommitTriggerLast": True,
                "sequential": True, "confidential": False, "dataloss": False, "dlq": False,
                "freshVariables": False,
            },
            "designer": {"orphans": []},
        },
    }


if __name__ == "__main__":
    sheets_conn, brevo_conn, spreadsheet_id = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    print(json.dumps(build(sheets_conn, brevo_conn, spreadsheet_id), indent=1, ensure_ascii=False))
