# Founders Insurance Agency — `wrapup.html` to Make.com Integration Handoff

**Purpose:** Technical handoff specification for wiring the standalone offline client intake & wrap-up tool (`wrapup.html`) to **Make.com**, **Google Sheets**, **Quo (formerly OpenPhone) SMS**, and **Brevo Transactional Email**, with clean schema alignment for future import into **Founders Portal (PostgreSQL)**.

---

## 1. System Overview & Three-Tier Data Firewall

`wrapup.html` is a zero-dependency, single-file HTML/CSS/Vanilla JS web app designed to run locally on a Chromebook (or private bookmark) across multiple pharmacy locations. When the agent clicks **Log & Send Summary** (or **Save & Clone for Spouse**), it sends a single HTTP `POST` request (`Content-Type: application/json`) to a **Make.com Custom Webhook**.

### Mandatory Privacy / Compliance Firewall (Already Enforced in `wrapup.html`)
1. **Tier 1 — Client-Facing Output:** Plain-English coverage recap, priorities, plans passed on, selected plan, Second-Opinion Promise, and active TPMO disclaimer. Routed to Brevo Email and `@media print`, and to Quo SMS (the SMS carries the TPMO disclaimer when **Settings → Include TPMO disclaimer in Quo SMS** is on, which is the default; it adds ~2 segments).
2. **Tier 2 — Internal CRM & Cross-Sell Pipeline:** Discovery triggers (Stage A), client hesitations (Stage D), CMS POA authority checks, household spouse links, Free-PDP Medigap underwriting status, HIP/ancillary pitch outcomes, SAR GI offer logs, and Q1 callback queues. **Sent in the Make.com JSON payload and logged to Google Sheets** — never printed, texted, or emailed to the client. The in-app labels for these fields say "CRM Only — Logged to Make/Sheets, Never Sent to Client".
3. **Tier 3 — Print-Only Local PHI (`#print-only-notes`):** Specific prescription names, dosages, or doctor notes. Rendered **only** inside `@media print`. **Never** stored in `localStorage` and **never** transmitted to Make.com, Google Sheets, Quo, or Brevo.

> **Instruction for Claude Code:** Preserve this three-tier separation. Do not add `#print-only-notes` or any `*_internal` / `pipeline_*` fields to Quo SMS or Brevo Email bodies.

### What Tier 2 still contains (vendor review)
The payload has no prescription names, but it does carry health-adjacent and financial-eligibility data that will sit in Make's execution logs and in Google Sheets:
* `discovery_stage_a_triggers_internal` (can include "New diagnosis or medication")
* `pipeline_medigap_uw_status` / `pipeline_medigap_uw_note` / `pipeline_do_not_repitch_medigap` (underwriting outcome, including "Uninsurable")
* `compliance_medicaid_lis_level` (Medicaid / LIS status)
* Free-text notes: `discovery_stage_a_notes_internal`, `discovery_stage_d_openness_internal`, `current_coverage_notes`, `decision_tradeoffs_next_steps`, `discovery_deal_breakers`

Before go-live, confirm you are comfortable with Make, Google Workspace, Quo, and Brevo holding this data (including whether a BAA is needed with any of them), and set Make's execution-log retention to the shortest period that still lets you debug.

---

## 2. Exact Webhook Payloads Sent by `wrapup.html`

### 2.1 Test Ping Payload (`Test Webhook` button in Settings)
Make.com **must** filter out test pings before writing to Google Sheets or triggering SMS/Email.
```json
{
  "test": true,
  "source": "Founders Wrap-Up Phase 1+2",
  "timestamp": "2026-12-02T21:30:00.000Z"
}
```

### 2.2 Production Submission Payload (Full Schema Sample — 107 fields)
Use this sample JSON with Make.com's **Redetermine data structure** so all fields are typed immediately. Numeric fields are filled with numbers (not `null`) on purpose, so Make types them as numbers; in real submissions they can be `null`.

```json
{
  "meta_submission_id": "e9ac005c-7bef-43a3-a0e9-8d42d3de3987",
  "meta_quo_call_id": "AC0123456789abcdef",
  "meta_timestamp": "2026-12-02T21:45:00.000Z",
  "meta_location": "Cannon Main (South)",
  "meta_county": "Cabarrus County, NC",
  "meta_state": "NC",
  "meta_appointment_date": "2026-12-02",
  "meta_delivery_pref": "Both (SMS + Email)",
  "meta_agent_name": "Tim Winslow",
  "meta_agency_name": "Founders Insurance Agency",
  "meta_agent_phone": "(704) 555-0199",

  "client_first_name": "Margaret",
  "client_last_name": "Henderson",
  "client_full_name": "Margaret Henderson",
  "client_phone_raw": "(704) 555-1234",
  "client_phone_e164": "+17045551234",
  "client_email": "margaret@example.com",
  "client_intake_url": "https://www.healthsherpa.com/...(unique link for this client)",

  "household_party_type": "Authorized Rep / POA",
  "household_group_id": "",
  "household_spouse_name": "",
  "household_is_primary_dm": true,
  "household_rep_name": "Sarah Henderson",
  "household_rep_relationship": "Adult Child",
  "household_rep_phone_e164": "+17045559876",
  "household_rep_email": "sarah@example.com",
  "household_recap_recipient": "Both",
  "household_cms_authority_internal": "Legal POA / State Authority Verified",
  "household_sms_targets": ["+17045551234", "+17045559876"],
  "household_email_targets": ["margaret@example.com", "sarah@example.com"],

  "current_enrollment_context": "Plan Discontinued (SAR)",
  "current_plan_type": "MAPD",
  "current_coverage_line": "Plan Discontinued (SAR) - MAPD - Humana Gold Plus H1036 - +VA",
  "current_carrier": "Humana",
  "current_plan_name": "Gold Plus H1036",
  "current_pdp_name": "",
  "current_secondary_coverage_csv": "VA",
  "current_coverage_notes": "Plan discontinuing 12/31",

  "compliance_under_65": false,
  "compliance_sms_consent": true,
  "compliance_tpmo_in_sms": true,
  "compliance_tpmo_source": "county",
  "compliance_tpmo_org_count": 6,
  "compliance_tpmo_product_count": 40,
  "compliance_sar_gi_medigap_offered": "Offered — Client Chose MAPD",
  "compliance_t65_part_b_effective": "",
  "compliance_t65_medigap_oep_ends": "",
  "compliance_t65_creditable_drug": "",
  "compliance_t65_cancel_prior_reminder_sent": false,
  "compliance_va_fills_outside_rx": "Yes — Fills Outside VA",
  "compliance_tfl_coordination_reviewed": false,
  "compliance_retiree_plan_impact_verified": false,
  "compliance_medicaid_lis_level": "",
  "compliance_m3p_discussed": true,
  "compliance_m3p_note_included": true,

  "discovery_stage_a_triggers_internal": "Plan discontinued (SAR); Prescription formulary / tier hike",
  "discovery_stage_a_notes_internal": "Concerned about upfront Tier 3 copay in January.",
  "discovery_priorities_ranked": ["Keep preferred pharmacy", "Comprehensive dental allowance", "Low max out-of-pocket (MOOP)"],
  "discovery_priorities_formatted": "#1 Keep preferred pharmacy, #2 Comprehensive dental allowance, #3 Low max out-of-pocket (MOOP)",
  "discovery_priorities_show_ranks": true,
  "discovery_deal_breakers": "Must keep preferred pharmacy",
  "discovery_stage_d_openness_internal": "Open to switching due to SAR termination.",

  "decision_plans_passed_on": [
    { "plan": "Humana Choice PPO", "reason": "High max out-of-pocket (MOOP) & preventive dental only" }
  ],
  "decision_plans_passed_on_text": "Humana Choice PPO (High max out-of-pocket (MOOP) & preventive dental only)",
  "decision_outcome": "Enrolled in New Plan",
  "decision_selected_plan_type": "MAPD",
  "decision_plan_selected": "UnitedHealthcare AARP Medicare Advantage Plan 1",
  "decision_coverage_start": "2027-01-01",
  "decision_selected_moop_internal": 7500,
  "decision_retention_anoc_reviewed": false,
  "decision_retention_doctors_confirmed": false,
  "decision_retention_pharmacy_confirmed": false,
  "decision_tradeoffs_next_steps": "Confirmed doctors and Cannon Pharmacy in network.",

  "pipeline_free_pdp_opportunity": false,
  "pipeline_medigap_aor_status": "",
  "pipeline_medigap_carrier": "",
  "pipeline_medigap_letter": "",
  "pipeline_medigap_approx_rate": 182.5,
  "pipeline_medigap_uw_status": "",
  "pipeline_medigap_uw_note": "",
  "pipeline_medigap_callback_month": "",
  "pipeline_do_not_repitch_medigap": false,
  "pipeline_medigap_dvh_interest": "",

  "pipeline_hip_applicable": true,
  "pipeline_hip_high_exposure": true,
  "pipeline_hip_pitch_status": "Pitched — Call Back Q1",
  "pipeline_hip_carrier": "",
  "pipeline_hip_daily_benefit": "",
  "pipeline_hip_riders_csv": "",
  "pipeline_hip_effective_date": "",
  "pipeline_hip_decline_reasons_csv": "",
  "pipeline_hip_existing_carrier": "",
  "pipeline_hip_interest_note": "Wants $300/day quote after holidays",
  "pipeline_hip_followup_month": "Jan",

  "pipeline_anc_dvh_status": "Not Pitched",
  "pipeline_anc_cancer_status": "Not Pitched",
  "pipeline_anc_life_status": "Not Pitched",
  "pipeline_q1_followup_needed": true,
  "pipeline_q1_tasks_csv": "HIP Outreach (Jan)",

  "next_steps": [
    { "owner_role": "agent", "owner_name": "Tim", "task": "Submit your enrollment application", "due_date": "2026-12-02", "due_label": "Today" },
    { "owner_role": "client", "owner_name": "Margaret", "task": "Watch the mail for your welcome packet and new ID card (usually within a few weeks)", "due_date": "", "due_label": "" }
  ],
  "next_steps_text": "Tim: Submit your enrollment application (Today); Margaret: Watch the mail for your welcome packet and new ID card (usually within a few weeks)",

  "dispatch_sms_body": "Hi Margaret & Sarah, thanks for meeting with me today!\nYour full summary & next steps are in your email.\n...\nReply STOP to opt out.",
  "dispatch_email_subject": "Your 2027 Medicare Summary & Next Steps — Founders Insurance Agency",
  "dispatch_email_body_text": "Hi Margaret and Sarah,\n\nThank you for sitting down with me today...",
  "dispatch_email_body_html": "<div style=\"font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:1.5;color:#1E293B;\"><p style=\"margin:0 0 10px;\">Hi Margaret and Sarah,</p>...</div>",
  "dispatch_tpmo_disclaimer": "We do not offer every plan available in your area...",
  "dispatch_confidentiality_notice": "This message and any attachments may contain confidential or private information..."
}
```

### Key Field Notes for Make.com Mapping
* `meta_submission_id` is a UUID that identifies one client record. It stays the same if the agent retries after a failed send (so Make can drop a duplicate), and changes when the agent deliberately resends, clones for a spouse, or resets the form. Use it as the primary key in Sheets and later in PostgreSQL.
* `meta_quo_call_id` is optional: the Quo call (activity) ID, starting with `AC`, for the call this wrap-up came from. It lets Founders Portal later attach the call's recording, transcript and summary to this record. The app shows a hint if the value doesn't start with `AC`. It is kept when cloning for a spouse (same call) and cleared on Reset.
* `client_intake_url` is optional: this client's own HealthSherpa intake link, where they can update contact info, demographics, drugs and pharmacy (it cannot enroll them). It is unique to one person, so it is **cleared when cloning for a spouse** and on Reset. Only full `https://` links are sent; the app warns if the link doesn't contain "healthsherpa". When present it is added to the SMS ("Update your contact info, doctors, Rx & pharmacy anytime here: …"), the email (an "Update My Information" button plus the plain link) and the printed handout. If the recap goes to both beneficiary and rep, both receive the link. The PlanEnroll/Integrity self-enrollment link is deliberately **not** included because it shows the wrong phone numbers.
* **Next steps (`next_steps`, `next_steps_text`)** come from the *Next Steps & To-Dos* card in Tab 2. Each item has an owner (Tim, Client, or Rep/POA), client-facing wording and an optional due date. Quick-add presets: Tim — submit application (today), confirm enrollment (+7 days), review drug costs (+2), check doctors (+2), follow-up call (+2), January check-in (Jan 15); Client — think it over & follow up (+2), ask doctor about lower-cost meds, watch for welcome packet/ID card, start using new ID card (coverage start date); Rep — review summary & send questions (+2). Suggested defaults follow the Decision Outcome (Enrolled → submit/confirm/watch card/start card; Staying → January check-in; Reviewing → think it over; Pending Dr/Rx → ask doctor + review drug costs) until the agent edits the list ("Reset to suggested" restores them). Custom to-dos can be added with any owner and date. The **January check-in** also adds "January check-in (ID card & questions)" to `pipeline_q1_tasks_csv`, so the client lands in `Q1_CrossSell_Queue`.
* `decision_coverage_start` is only set for "Enrolled in New Plan": defaults to Jan 1 when the appointment is on/after Oct 15, otherwise the 1st of next month; editable.
* **SMS is a short pointer, never the full recap, and never names a plan.** It greets the recipient(s), says the full summary is in their email (when an email is going), lists up to 3 client/rep next steps with short dates ("by Fri 12/5"), adds Tim's own next steps only for text-only recaps, includes the intake link only for text-only recaps (the email has it as a button), then the second-opinion nudge, "Questions? Just reply. – Tim Winslow, Founders Insurance Agency", the TPMO disclaimer (Settings toggle) and "Reply STOP to opt out." Typical length: ~550 chars / 4 segments with TPMO, ~320 chars / 3 segments without.
* **Email** is a 600px table layout with inline styles: header band → greeting → *Your Decision* card (outcome, plan, plan type, coverage start) → *Next Steps* grouped by person with due-date pills → *Key Dates* (Dec 7 AEP end / Mar 31 MA-OEP end, 12/31 SAR end, coverage start, Jan 1–Mar 31 MA Open Enrollment for MA plans, T-65 Medigap OEP end) → *What We Reviewed* (coverage today, priorities, must-haves, meeting notes, plans passed on) → important notes → intake button → second-opinion promise → Call Me / Text Me buttons + signature → TPMO & confidentiality footer. The printed handout carries the same Next Steps and Key Dates boxes.
* `meta_delivery_pref` is always one of 4 exact strings: `"Print Only"`, `"SMS (Quo)"`, `"Email (Brevo)"`, or `"Both (SMS + Email)"`.
* `household_sms_targets` is an array of pre-validated **E.164** strings (`+1XXXXXXXXXX`). It may contain 0, 1, or 2 numbers (when `Authorized Rep / POA` + `Both` is chosen).
* `household_email_targets` is an array of 0, 1, or 2 email addresses.
* When the recap goes to **both** the beneficiary and the rep, one message body is sent to both, so the greeting addresses both ("Hi Margaret & Sarah"). Rep-only recaps address the rep; beneficiary-only recaps address the beneficiary.
* `compliance_sms_consent` is `true` only when SMS was chosen **and** the agent ticked the consent box. The app blocks SMS sends without it; Branch B also checks it (belt and braces).
* `dispatch_email_body_html` uses **inline hex styles only** (no CSS classes or `var(--…)` tokens), so it renders correctly in Brevo, Gmail, and Outlook.
* Client-facing years and deadlines are derived from `meta_appointment_date`: Oct–Dec appointments review next year's coverage; "before Dec 7" appears only Oct 15–Dec 7, "before Mar 31" only Jan 1–Mar 31, and no deadline otherwise. The Part D cap in the M3P note comes from `PART_D_OOP_CAP` in `wrapup.html` — update it each fall.
* All scalar Google Sheets fields use `snake_case` names so they map cleanly to PostgreSQL tables in Founders Portal later.

---

## 3. Google Sheets Setup (Founders Workspace)

Create one Google Sheet named **`Founders_Meeting_Summaries_2027`** with **three tabs**. Paste each comma-separated header row into Row 1, then use **Data → Split text to columns** (or import as CSV).

### Tab 1: `AEP_Meeting_Summaries` (Master Log — Every Real Submission)
The last three columns are a record of exactly what was sent to the client.

```text
meta_submission_id,meta_quo_call_id,meta_timestamp,meta_appointment_date,meta_location,meta_county,meta_state,meta_delivery_pref,meta_agent_name,client_first_name,client_last_name,client_full_name,client_phone_e164,client_email,household_party_type,household_group_id,household_spouse_name,household_is_primary_dm,household_rep_name,household_rep_relationship,household_rep_phone_e164,household_rep_email,household_recap_recipient,household_cms_authority_internal,current_enrollment_context,current_plan_type,current_carrier,current_plan_name,current_pdp_name,current_secondary_coverage_csv,current_coverage_notes,compliance_under_65,compliance_sms_consent,compliance_tpmo_in_sms,compliance_tpmo_source,compliance_tpmo_org_count,compliance_tpmo_product_count,compliance_sar_gi_medigap_offered,compliance_t65_part_b_effective,compliance_t65_medigap_oep_ends,compliance_t65_creditable_drug,compliance_t65_cancel_prior_reminder_sent,compliance_va_fills_outside_rx,compliance_tfl_coordination_reviewed,compliance_retiree_plan_impact_verified,compliance_medicaid_lis_level,compliance_m3p_discussed,compliance_m3p_note_included,discovery_stage_a_triggers_internal,discovery_stage_a_notes_internal,discovery_priorities_formatted,discovery_deal_breakers,discovery_stage_d_openness_internal,decision_plans_passed_on_text,decision_outcome,decision_selected_plan_type,decision_plan_selected,decision_selected_moop_internal,decision_retention_anoc_reviewed,decision_retention_doctors_confirmed,decision_retention_pharmacy_confirmed,decision_tradeoffs_next_steps,pipeline_free_pdp_opportunity,pipeline_medigap_aor_status,pipeline_medigap_carrier,pipeline_medigap_letter,pipeline_medigap_approx_rate,pipeline_medigap_uw_status,pipeline_medigap_uw_note,pipeline_medigap_callback_month,pipeline_do_not_repitch_medigap,pipeline_medigap_dvh_interest,pipeline_hip_applicable,pipeline_hip_high_exposure,pipeline_hip_pitch_status,pipeline_hip_carrier,pipeline_hip_daily_benefit,pipeline_hip_riders_csv,pipeline_hip_effective_date,pipeline_hip_decline_reasons_csv,pipeline_hip_existing_carrier,pipeline_hip_interest_note,pipeline_hip_followup_month,pipeline_anc_dvh_status,pipeline_anc_cancer_status,pipeline_anc_life_status,pipeline_q1_followup_needed,pipeline_q1_tasks_csv,dispatch_sms_body,dispatch_email_subject,dispatch_email_body_text,client_intake_url,next_steps_text,decision_coverage_start
```

### Tab 2: `Q1_CrossSell_Queue` (Actionable Jan–Mar Call List)
Only populated when `pipeline_q1_followup_needed` is `true`.

```text
meta_submission_id,meta_appointment_date,meta_location,meta_county,client_full_name,client_phone_e164,client_email,household_party_type,household_rep_name,household_rep_phone_e164,pipeline_q1_tasks_csv,pipeline_free_pdp_opportunity,pipeline_medigap_carrier,pipeline_medigap_letter,pipeline_medigap_approx_rate,pipeline_medigap_uw_status,pipeline_medigap_uw_note,pipeline_medigap_callback_month,pipeline_medigap_dvh_interest,pipeline_hip_high_exposure,decision_selected_moop_internal,pipeline_hip_pitch_status,pipeline_hip_followup_month,pipeline_hip_interest_note,pipeline_anc_dvh_status,pipeline_anc_cancer_status,pipeline_anc_life_status,q1_outreach_status
```
*(Leave `q1_outreach_status` set to `"Pending"` in Make.com so Tim can filter open vs. completed calls in Q1.)*

### Tab 3: `Dispatch_Log` (One Row per SMS/Email Attempt)
Written by Make after each Quo/Brevo send (success or failure), so you can prove what was delivered and spot failures.

```text
meta_submission_id,logged_at,channel,recipient,status,provider_message_id,error_message
```

---

## 4. Make.com Scenario Architecture

Build **one scenario** named **`Founders — Plan Summary & Q1 Pipeline`** following this flow:

```text
[1. Custom Webhook]
        │
        ├── (Filter 0: `meta_timestamp` exists → ignores test pings)
        ▼
[1a. Data Store: Get a Record (key = meta_submission_id)]
        │
        ├── (Filter 0b: record does not exist → ignores duplicate retries)
        ▼
[1b. Data Store: Add/Replace a Record (key = meta_submission_id)]
        ▼
[2. Google Sheets: Add Row -> AEP_Meeting_Summaries]
        │
        ▼
[3. Router]
   ├── Branch A (Q1 Follow-Up Queue) ──> [4A. Google Sheets: Add Row -> Q1_CrossSell_Queue]
   ├── Branch B (Quo SMS Dispatch)   ──> [4B. Iterator: household_sms_targets[]] ──> [5B. Quo Send SMS] ──> [6B. Sheets: Add Row -> Dispatch_Log]
   └── Branch C (Brevo Email)        ──> [4C. Iterator: household_email_targets[]] ──> [5C. Brevo Send Email] ──> [6C. Sheets: Add Row -> Dispatch_Log]
```

### Module 1: Webhooks → Custom Webhook
1. Create a new webhook named `Founders Wrap-Up Webhook`.
2. Copy the generated `https://hook.<region>.make.com/...` URL.
3. Click **Redetermine data structure**, then send the sample JSON in Section 2.2 via `curl` (or paste the URL into `wrapup.html` Settings and submit a test client) so Make learns all fields and array types (`household_sms_targets[]`, `household_email_targets[]`).

> **What a green toast means:** Make answers HTTP 200 as soon as it receives the request — even if the scenario is off (it queues) or fails later. The app therefore says "Received by Make.com… check the scenario's run history to confirm delivery." `Dispatch_Log` is the real delivery record.

### Filter 0 (Between Module 1 and 1a — Ignore Test Pings)
* **Label:** `Ignore Test Pings`
* **Condition:** `1.meta_timestamp` → **Basic operators: Exists**
* *Why:* The test ping (`{ "test": true, ... }`) has no `meta_timestamp`. Filtering on a field that **is** in the learned data structure is more reliable than filtering on `test`, which is not in the structure learned from Section 2.2 and may not be selectable in the filter UI.

### Modules 1a / 1b + Filter 0b — Duplicate Guard
* Create a Data Store `wrapup_submissions` (key = text; one field `received_at`).
* **1a:** Data Store → **Get a Record**, Key = `{{1.meta_submission_id}}`.
* **Filter 0b:** `Ignore Duplicate Retries` — `1a.received_at` → **Does not exist**.
* **1b:** Data Store → **Add/Replace a Record**, Key = `{{1.meta_submission_id}}`, `received_at` = `{{now}}`.
* *Why:* If a send times out in the browser but Make actually received it, the agent's retry carries the same `meta_submission_id` and is dropped here, so the client is not texted twice. A deliberate resend (after the app's "already sent" confirmation) gets a new ID and goes through.

### Module 2: Google Sheets → Add a Row (`AEP_Meeting_Summaries`)
* **Spreadsheet:** `Founders_Meeting_Summaries_2027`
* **Sheet Name:** `AEP_Meeting_Summaries`
* **Mapping:** Map each column 1-to-1 to the identically named webhook key from Module 1.
* *Runs for every real submission*, including `Print Only`, guaranteeing a timestamped audit log even when no digital message is sent.

### Module 3: Flow Control → Router

#### Branch A — Q1 Cross-Sell Follow-Up Queue
* **Filter Label:** `Q1 Cross-Sell Needed`
* **Condition:** `1.pipeline_q1_followup_needed` → **Boolean: Equal to** → `true`
* **Module 4A:** Google Sheets → Add a Row → `Q1_CrossSell_Queue`
  * Map columns 1-to-1 from Module 1.
  * Hardcode `q1_outreach_status` = `Pending`.

#### Branch B — Quo (OpenPhone) SMS Dispatch
* **Filter Label:** `Send Quo SMS`
* **Conditions (AND):**
  1. `1.meta_delivery_pref` → **Text: Contains (case insensitive)** → `SMS`
  2. `length(1.household_sms_targets)` → **Numeric: Greater than** → `0`
  3. `1.compliance_sms_consent` → **Boolean: Equal to** → `true`
* **Module 4B:** Flow Control → **Iterator**
  * **Array:** `1.household_sms_targets`
* **Module 5B:** **Quo (OpenPhone) → Send a Text Message (SMS)** *(preferred if Make lists a native Quo/OpenPhone app — verify in the Make app directory)*
  * **Connection:** Quo API Key (from Quo `Settings → Workspace → API`).
  * **From:** Tim's own Quo line **(704) 935-4796** (Quo phone-number ID `PNrMwaLS7w`). Never the shared agency line or another agent's number.
  * **To:** `4B.value` (already E.164 formatted by `wrapup.html`).
  * **Content / Message:** `1.dispatch_sms_body` (already includes the TPMO disclaimer when enabled, and ends with `Reply STOP to opt out.`)
* **Fallback (if using Make's HTTP → Make a Request module instead of a native app):**
  * **URL:** `https://api.openphone.com/v1/messages`
  * **Method:** `POST`
  * **Headers:** `Authorization: <QUO_API_KEY>` (OpenPhone/Quo uses the raw key without a `Bearer ` prefix — verify in Quo API docs), `Content-Type: application/json`
  * **Body:**
    ```json
    {
      "content": "{{1.dispatch_sms_body}}",
      "from": "+17049354796",
      "to": ["{{4B.value}}"]
    }
    ```
* **Module 6B:** Google Sheets → Add a Row → `Dispatch_Log`: `meta_submission_id`=`{{1.meta_submission_id}}`, `logged_at`=`{{now}}`, `channel`=`SMS`, `recipient`=`{{4B.value}}`, `status`=`sent`, `provider_message_id`= the message ID from 5B's output.
* **Error handler on 5B:** right-click 5B → **Add error handler** → Google Sheets Add Row → `Dispatch_Log` with `status`=`failed` and `error_message`=`{{error.message}}`, then **Resume/Ignore** so the other recipient and Branch C still run.
* **Quo Prerequisites:**
  * Active US Carrier Registration (A2P 10DLC) on the sending number. The campaign's opt-in description should match how consent is collected: the agent asks in person and ticks the **SMS consent** box, which is logged as `compliance_sms_consent`.
  * Positive prepaid API messaging balance in Quo (check current per-segment pricing; the app's segment counter assumes $0.01/segment).

#### Branch C — Brevo Transactional Email Dispatch
* **Filter Label:** `Send Brevo Email`
* **Conditions (AND):**
  1. `1.meta_delivery_pref` → **Text: Contains (case insensitive)** → `Email`
  2. `length(1.household_email_targets)` → **Numeric: Greater than** → `0`
* **Module 4C:** Flow Control → **Iterator**
  * **Array:** `1.household_email_targets`
* **Module 5C:** **Brevo → Send a Transactional Email**
  * **Sender:** Verified Founders Insurance email (e.g., `tim@foundersinsurance...`) & Name `{{1.meta_agent_name}} — {{1.meta_agency_name}}`.
  * **Reply-To:** Tim's direct reply inbox.
  * **To Email:** `4C.value`
  * **Subject:** `{{1.dispatch_email_subject}}`
  * **Option 1 (Recommended — Direct HTML):** `HTML Content` = `{{1.dispatch_email_body_html}}`, `Text Content` = `{{1.dispatch_email_body_text}}`. The HTML is inline-styled and already adjusts greetings for Authorized Reps, Staying-on-Current-Plan wording, SAR notices, T-65 cancel-prior reminders, M3P explainers, and the Second-Opinion Promise.
  * **Option 2 (Brevo Template):** Create a branded Brevo template using params `client_first_name`, `current_coverage_line`, `discovery_priorities_formatted`, `discovery_deal_breakers`, `decision_plans_passed_on_text`, `decision_plan_selected`, `decision_tradeoffs_next_steps`, `dispatch_tpmo_disclaimer`, and `dispatch_confidentiality_notice` (all present in the payload). You would have to re-create the conditional wording yourself.
* **Module 6C + error handler:** same as 6B with `channel`=`Email`, `recipient`=`{{4C.value}}`, `provider_message_id`= Brevo's `messageId`.

---

## 5. Connecting `wrapup.html` to Make.com

You have two options to set the webhook URL in `wrapup.html`:
1. **Runtime (`localStorage` — Best for quick testing):** Open `wrapup.html` → click **Settings** in the top-right header → paste the Make.com Webhook URL → click **Save Settings** → click **Test Webhook**.
2. **Hardcoded Default (Best across multiple devices/browsers):** In `wrapup.html`, search for `DEFAULT_WEBHOOK_URL` (top of the `<script>` block) and set:
   ```js
   const DEFAULT_WEBHOOK_URL = "https://hook.us1.make.com/YOUR_ACTUAL_WEBHOOK_ID";
   ```

### Browser / CORS Note
* Because the app sends `Content-Type: application/json`, the browser makes a CORS preflight request first. Make webhooks are expected to allow this, but **confirm it** by clicking **Test Webhook** from the exact place the agents will open the tool (the `file://` bookmark on the Chromebook, or the hosted URL).
* If the test fails with a network/CORS error, host `wrapup.html` behind a private URL on the Founders VPS (e.g., behind Basic Auth/Tailscale) and test again.

---

## 6. End-to-End Verification Checklist (Run Before Go-Live)

1. **Test Ping Isolation:** Click **Test Webhook** in `wrapup.html` Settings. Verify green toast appears, Make execution stops at Filter 0, and **0 rows** are added to Google Sheets.
2. **Print-Only Audit Log:** Select `Print Only`, enter a dummy client (leave Phone & Email blank), add a note in **Print-Only Private Notes (PHI)**, and click **Log & Send Summary**. Verify:
   * Row appears in `AEP_Meeting_Summaries`.
   * Branch B (Quo) and Branch C (Brevo) do **not** execute.
   * Print-Only PHI text does **not** appear anywhere in the Make execution log or Google Sheet.
3. **SMS Consent Gate:** Choose `SMS (Quo)` and click **Log & Send Summary** without ticking the SMS consent box. Verify the app blocks the send and highlights the consent box. Tick it and send; verify the SMS ends with `Reply STOP to opt out.` and the row shows `compliance_sms_consent = TRUE`.
4. **Authorized Rep (`Both`) Dual Dispatch:** Set Party = `Authorized Rep / POA`, Delivery = `Both (SMS + Email)`, Recipient = `Both`, using two of Tim's test phone numbers/emails. Verify the Iterator sends 2 SMS messages and 2 emails greeting both people (`"Hi [Client] & [Rep first name], great meeting today!..."`), and `Dispatch_Log` gets 4 rows. Repeat with Recipient = `Send to Rep` and verify the rep-oriented greeting (`"Hi [Rep Name], here is the 2027 Medicare summary we reviewed today for [Client]..."`).
5. **Duplicate-Send Guard:** After a successful send, click **Log & Send Summary** again (button reads "Sent ✓ — Send Again?"). Verify a confirmation appears; **Cancel** sends nothing. Then, in Make, replay the original execution (same `meta_submission_id`) and verify Filter 0b stops it.
6. **Spouse Clone Flow:** Set Party = `Spouse Manages Both`, enter Spouse Name, click **Save & Clone for Spouse**. Verify Spouse 1 logs with a generated `HH-XXXXXX` `household_group_id`, and Spouse 2 inherits the exact same `household_group_id`, county, contact info, and shared priorities while clearing individual plan/medical fields, the SMS consent box, and the submission ID. With **no** webhook configured, verify the app asks before clearing Spouse 1.
7. **Q1 Pipeline Routing:** Submit a `Medigap + PDP` client marked `Outside Agent / Direct (Free PDP)` + `Likely Insurable (Shop Q1)`, and an `MAPD` client with MOOP `7500` + HIP `Pitched — Call Back Q1`. Verify both populate `AEP_Meeting_Summaries` **and** appear in `Q1_CrossSell_Queue` with `q1_outreach_status = Pending`.
8. **Season Wording:** Set the appointment date to a February date and verify the SMS says "before Mar 31"; set it to a September date and verify no deadline appears.

---

## 7. Quick Handoff Tasks for Claude Code (Optional Upgrades)

1. ~~**Add `dispatch_email_body_html`** to the payload~~ — **Done.** The HTML is now inline-styled and safe for Brevo.
2. **Generate a Make.com Scenario Blueprint JSON** (or configure via Make MCP/API) using the exact modules, filters, and mappings in Section 4.
3. **Post-AEP PostgreSQL Migration Script:** Write a Python/Node import script that reads `AEP_Meeting_Summaries`, `Q1_CrossSell_Queue`, and `Dispatch_Log` into **Founders Portal** PostgreSQL tables, using `meta_submission_id` as the primary key, `household_group_id` to link spouses, and `pipeline_do_not_repitch_medigap` to set permanent underwriting suppression flags.

---

## 8. Changelog (this revision)

* `wrapup.html`: added `meta_submission_id`, duplicate-send confirmation, SMS consent checkbox + `compliance_sms_consent`, `Reply STOP to opt out.` line, optional TPMO disclaimer in SMS (`compliance_tpmo_in_sms`, on by default), `current_coverage_line`, inline-styled `dispatch_email_body_html`, date-aware years/deadlines, a joint greeting when the recap goes to both beneficiary and rep, a confirmation before cloning without a webhook, honest "Received by Make" toasts, and corrected "CRM only" field labels.
* Handoff: Filter 0 now checks `meta_timestamp`; added the duplicate guard, `Dispatch_Log` tab and error handlers, consent filter on Branch B, new Sheet columns, typed numeric sample values, and corrected header/line-number/CORS notes.

---

## 9. Live Build (Make.com, us2 zone)

| Item | Value |
|---|---|
| Scenario | **Founders — Plan Summary & Q1 Pipeline** (ID `7293589`), runs immediately, sequential processing |
| Webhook | **Founders Wrap-Up Webhook** (hook ID `3140924`). The URL is **not** stored in this repo — anyone with it could make the scenario text from Tim's number. Paste it into `wrapup.html` → Settings. |
| Duplicate guard | Data store `wrapup_submissions` (ID `217879`), key = `meta_submission_id`, stores only `received_at` |
| Google Sheet | `Founders_Meeting_Summaries_2027` in tim@foundersinsuranceagency.com's Drive — https://docs.google.com/spreadsheets/d/1yJh-mT8U3JdJ7urUgXfj5dNVyyggyWfNHR4ZGaVLwVk/edit (tabs: `AEP_Meeting_Summaries`, `Q1_CrossSell_Queue`, `Dispatch_Log`) |
| Sheets connection | "Founders Wrap-Up Google Sheets (Founders)" (ID `12660768`, tim@foundersinsuranceagency.com) |
| Quo connection | "Timothy's Quo connection" (ID `11580929`); **From is pinned to `PNrMwaLS7w` = (704) 935-4796**. The connection can see other workspace numbers; the scenario never uses them. |
| Brevo connection | "Founders Brevo" (ID `12660743`); sender & reply-to `tim@foundersinsuranceagency.com` (must be a verified Brevo sender) |
| Blueprint source | `make/build_blueprint.py` → `make/blueprint.json` |

Module order: Webhook → (Filter: `meta_timestamp` & `meta_submission_id` exist) Data store *Check existence* → (Filter: not a duplicate) Sheets *Add row* `AEP_Meeting_Summaries` → Data store *Add record* → Router → A: Sheets `Q1_CrossSell_Queue` · B: Iterator → Quo SMS → `Dispatch_Log` (error handler logs `failed` then Ignore) · C: Iterator → Brevo → `Dispatch_Log` (same error handling).

Writing the master row **before** recording the submission ID means a failed Sheets write can be retried safely; a retry after success is dropped.

### Verified on 2026-12-03 (no texts or emails sent)
* Test ping → stopped at the first filter (1 operation), no rows.
* Print Only dummy client (`ZZTEST DeleteMe`, MAPD, MOOP 7500, HIP "Call Back Q1") → master row + Q1 row written, SMS/Email branches skipped (5 operations).
* Same payload re-sent → stopped at the duplicate filter (2 operations).
* CORS preflight with `Origin: null` (a `file://` page) → `200`, `access-control-allow-origin: *`.

### Fixed 2026-12-03
* First live SMS failed with `[400] /setInboxStatus: must be equal to one of the allowed values` (logged correctly in `Dispatch_Log`; the email in the same run was delivered). The Quo module was sending its optional "Set Inbox Status" field as an empty string; that field is now omitted.

* Live end-to-end test (Both: SMS + Email to Tim's own contact) succeeded: text delivered from (704) 935-4796, email delivered via Brevo, and `Dispatch_Log` recorded both as `sent` with provider IDs (Quo `AC…`, Brevo `<…@smtp-relay.mailin.fr>`).

### Still to do
* Delete the `ZZTEST DeleteMe` test rows from `AEP_Meeting_Summaries` and `Q1_CrossSell_Queue`.
* After live tests pass, consider turning on **Scenario settings → Data is confidential** so Make stops storing execution data (client details) in its logs.
