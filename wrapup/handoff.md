# Founders Insurance Agency — `wrapup.html` to Make.com Integration Handoff

**Purpose:** Technical handoff specification for wiring the standalone offline client intake & wrap-up tool (`wrapup.html`) to **Make.com**, **Google Sheets**, **Quo (formerly OpenPhone) SMS**, and **Brevo Transactional Email**, with clean schema alignment for future import into **Founders Portal (PostgreSQL)**.

---

## 1. System Overview & Three-Tier Data Firewall

`wrapup.html` is a zero-dependency, single-file HTML/CSS/Vanilla JS web app designed to run locally on a Chromebook (or private bookmark) across multiple pharmacy locations. When the agent clicks **Log & Send Summary** (or **Save & Clone for Spouse**), it sends a single HTTP `POST` request (`Content-Type: application/json`) to a **Make.com Custom Webhook**.

### Mandatory Privacy / Compliance Firewall (Already Enforced in `wrapup.html`)
1. **Tier 1 — Client-Facing Output:** Plain-English coverage recap, priorities, plans passed on, selected plan, Second-Opinion Promise, and active TPMO disclaimer. Routed to Quo SMS, Brevo Email, and `@media print`.
2. **Tier 2 — Internal CRM & Cross-Sell Pipeline:** Discovery triggers (Stage A), client hesitations (Stage D), CMS POA authority checks, household spouse links, Free-PDP Medigap underwriting status, HIP/ancillary pitch outcomes, SAR GI offer logs, and Q1 callback queues. **Sent in the Make.com JSON payload only** — never printed, texted, or emailed.
3. **Tier 3 — Print-Only Local PHI (`#print-only-notes`):** Specific prescription names, dosages, or doctor notes. Rendered **only** inside `@media print`. **Never** stored in `localStorage` and **never** transmitted to Make.com, Google Sheets, Quo, or Brevo.

> **Instruction for Claude Code:** Preserve this three-tier separation. Do not add `#print-only-notes` or any `*_internal` / `pipeline_*` fields to Quo SMS or Brevo Email bodies.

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

### 2.2 Production Submission Payload (Full Schema Sample)
Use this sample JSON with Make.com's **Redetermine data structure** (or via `curl` / Make API blueprint creation) so all 85+ fields are typed immediately:

```json
{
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
  "current_carrier": "Humana",
  "current_plan_name": "Gold Plus H1036",
  "current_pdp_name": "",
  "current_secondary_coverage_csv": "VA",
  "current_coverage_notes": "Plan discontinuing 12/31",

  "compliance_under_65": false,
  "compliance_tpmo_source": "signature",
  "compliance_tpmo_org_count": null,
  "compliance_tpmo_product_count": null,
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
  "decision_selected_moop_internal": 7500,
  "decision_retention_anoc_reviewed": false,
  "decision_retention_doctors_confirmed": false,
  "decision_retention_pharmacy_confirmed": false,
  "decision_tradeoffs_next_steps": "Confirmed doctors and Cannon Pharmacy in network.",

  "pipeline_free_pdp_opportunity": false,
  "pipeline_medigap_aor_status": "",
  "pipeline_medigap_carrier": "",
  "pipeline_medigap_letter": "",
  "pipeline_medigap_approx_rate": null,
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

  "dispatch_sms_body": "Hi Sarah Henderson, here is the 2027 Medicare summary we reviewed today for Margaret:...",
  "dispatch_email_subject": "2027 Medicare Plan Summary for Margaret — Founders Insurance Agency",
  "dispatch_email_body_text": "Hi Sarah Henderson,\n\nThank you for sitting down with me today...",
  "dispatch_tpmo_disclaimer": "We do not offer every plan available in your area...",
  "dispatch_confidentiality_notice": "This message and any attachments may contain confidential or private information..."
}
```

### Key Field Notes for Make.com Mapping
* `meta_delivery_pref` is always one of 4 exact strings: `"Print Only"`, `"SMS (Quo)"`, `"Email (Brevo)"`, or `"Both (SMS + Email)"`.
* `household_sms_targets` is an array of pre-validated **E.164** strings (`+1XXXXXXXXXX`). It may contain 0, 1, or 2 numbers (when `Authorized Rep / POA` + `Both` is chosen).
* `household_email_targets` is an array of 0, 1, or 2 email addresses.
* All scalar Google Sheets fields use `snake_case` names so they map cleanly to PostgreSQL tables in Founders Portal later.
* **Optional 1-Line HTML Enhancement:** Currently `wrapup.html` sends `dispatch_email_body_text` (plain text) in `payload`, while rendering `emailBodyHtml` in the UI preview. If you want Brevo to send the exact formatted HTML directly without maintaining a separate Brevo template, add `dispatch_email_body_html: emailBodyHtml,` right after `dispatch_email_body_text` inside `compileAll()` in `wrapup.html`.

---

## 3. Google Sheets Setup (Founders Workspace)

Create one Google Sheet named **`Founders_Meeting_Summaries_2027`** with **two tabs**.

### Tab 1: `AEP_Meeting_Summaries` (Master Log — Every Real Submission)
Paste this tab-separated header row into Row 1 (`A1` onward) or import as CSV:

```text
meta_timestamp,meta_appointment_date,meta_location,meta_county,meta_state,meta_delivery_pref,meta_agent_name,client_first_name,client_last_name,client_full_name,client_phone_e164,client_email,household_party_type,household_group_id,household_spouse_name,household_is_primary_dm,household_rep_name,household_rep_relationship,household_rep_phone_e164,household_rep_email,household_recap_recipient,household_cms_authority_internal,current_enrollment_context,current_plan_type,current_carrier,current_plan_name,current_pdp_name,current_secondary_coverage_csv,current_coverage_notes,compliance_under_65,compliance_tpmo_source,compliance_tpmo_org_count,compliance_tpmo_product_count,compliance_sar_gi_medigap_offered,compliance_t65_part_b_effective,compliance_t65_medigap_oep_ends,compliance_t65_creditable_drug,compliance_t65_cancel_prior_reminder_sent,compliance_va_fills_outside_rx,compliance_tfl_coordination_reviewed,compliance_retiree_plan_impact_verified,compliance_medicaid_lis_level,compliance_m3p_discussed,compliance_m3p_note_included,discovery_stage_a_triggers_internal,discovery_stage_a_notes_internal,discovery_priorities_formatted,discovery_deal_breakers,discovery_stage_d_openness_internal,decision_plans_passed_on_text,decision_outcome,decision_selected_plan_type,decision_plan_selected,decision_selected_moop_internal,decision_retention_anoc_reviewed,decision_retention_doctors_confirmed,decision_retention_pharmacy_confirmed,decision_tradeoffs_next_steps,pipeline_free_pdp_opportunity,pipeline_medigap_aor_status,pipeline_medigap_carrier,pipeline_medigap_letter,pipeline_medigap_approx_rate,pipeline_medigap_uw_status,pipeline_medigap_uw_note,pipeline_medigap_callback_month,pipeline_do_not_repitch_medigap,pipeline_medigap_dvh_interest,pipeline_hip_applicable,pipeline_hip_high_exposure,pipeline_hip_pitch_status,pipeline_hip_carrier,pipeline_hip_daily_benefit,pipeline_hip_riders_csv,pipeline_hip_effective_date,pipeline_hip_decline_reasons_csv,pipeline_hip_existing_carrier,pipeline_hip_interest_note,pipeline_hip_followup_month,pipeline_anc_dvh_status,pipeline_anc_cancer_status,pipeline_anc_life_status,pipeline_q1_followup_needed,pipeline_q1_tasks_csv
```

### Tab 2: `Q1_CrossSell_Queue` (Actionable Jan–Mar Call List)
Only populated when `pipeline_q1_followup_needed` is `true`.

```text
meta_appointment_date,meta_location,meta_county,client_full_name,client_phone_e164,client_email,household_party_type,household_rep_name,household_rep_phone_e164,pipeline_q1_tasks_csv,pipeline_free_pdp_opportunity,pipeline_medigap_carrier,pipeline_medigap_letter,pipeline_medigap_approx_rate,pipeline_medigap_uw_status,pipeline_medigap_uw_note,pipeline_medigap_callback_month,pipeline_medigap_dvh_interest,pipeline_hip_high_exposure,decision_selected_moop_internal,pipeline_hip_pitch_status,pipeline_hip_followup_month,pipeline_hip_interest_note,pipeline_anc_dvh_status,pipeline_anc_cancer_status,pipeline_anc_life_status,q1_outreach_status
```
*(Leave `q1_outreach_status` set to `"Pending"` in Make.com so Tim can filter open vs. completed calls in Q1.)*

---

## 4. Make.com Scenario Architecture

Build **one scenario** named **`Founders — Plan Summary & Q1 Pipeline`** following this exact flow:

```text
[1. Custom Webhook]
        │
        ├── (Filter 0: `test` does not exist)
        ▼
[2. Google Sheets: Add Row -> AEP_Meeting_Summaries]
        │
        ▼
[3. Router]
   ├── Branch A (Q1 Follow-Up Queue) ──> [4A. Google Sheets: Add Row -> Q1_CrossSell_Queue]
   ├── Branch B (Quo SMS Dispatch)   ──> [4B. Iterator: household_sms_targets[]] ──> [5B. Quo Send SMS]
   └── Branch C (Brevo Email)        ──> [4C. Iterator: household_email_targets[]] ──> [5C. Brevo Send Email]
```

### Module 1: Webhooks → Custom Webhook
1. Create a new webhook named `Founders Wrap-Up Webhook`.
2. Copy the generated `https://hook.<region>.make.com/...` URL.
3. Click **Redetermine data structure**, then send the sample JSON in Section 2.2 via `curl` (or paste into `wrapup.html` Settings and submit a test client) so Make learns all fields and array types (`household_sms_targets[]`, `household_email_targets[]`).

### Filter 0 (Between Module 1 and Module 2 — Ignore Test Pings)
* **Label:** `Ignore Test Pings`
* **Condition:** `1.test` → **Basic operators: Does not exist** *(OR `1.test` ≠ `true`)*
* *Why:* Clicking **Test Webhook** in `wrapup.html` sends `{ "test": true, ... }`. Make will immediately return HTTP `200 Accepted` to confirm connectivity without logging junk rows or texting anyone.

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
* **Module 4B:** Flow Control → **Iterator**
  * **Array:** `1.household_sms_targets`
* **Module 5B:** **Quo (OpenPhone) → Send a Text Message (SMS)** *(Preferred native app)*
  * **Connection:** Quo API Key (from Quo `Settings → Workspace → API`).
  * **From:** Select Tim's registered 10DLC Founders Insurance Quo number (e.g., `+1704...`).
  * **To:** `4B.value` (already E.164 formatted by `wrapup.html`).
  * **Content / Message:** `1.dispatch_sms_body`
* **Fallback (if using Make's HTTP → Make a Request module instead of the native Quo app):**
  * **URL:** `https://api.openphone.com/v1/messages`
  * **Method:** `POST`
  * **Headers:** `Authorization: <QUO_API_KEY>` (note: OpenPhone/Quo API uses raw key without `Bearer ` prefix — verify in Quo API docs), `Content-Type: application/json`
  * **Body:**
    ```json
    {
      "content": "{{1.dispatch_sms_body}}",
      "from": "+1704XXXXXXX",
      "to": ["{{4B.value}}"]
    }
    ```
* **Quo Prerequisites:**
  * Active US Carrier Registration (A2P 10DLC) on the sending number.
  * Positive prepaid API messaging balance in Quo ($0.01/outgoing segment; standard wrap-up is ~3–5 segments = $0.03–$0.05).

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
  * **Option 1 (Fastest — Direct HTML):** Add `dispatch_email_body_html: emailBodyHtml` to `payload` in `wrapup.html` (1 line) and map `HTML Content` = `{{1.dispatch_email_body_html}}` and `Text Content` = `{{1.dispatch_email_body_text}}`.
  * **Option 2 (Brevo Template):** Create a branded Brevo template using params `client_first_name`, `current_coverage_line`, `discovery_priorities_formatted`, `discovery_deal_breakers`, `decision_plans_passed_on_text`, `decision_plan_selected`, `decision_tradeoffs_next_steps`, `dispatch_tpmo_disclaimer`, and `dispatch_confidentiality_notice`. *(Option 1 is recommended because `wrapup.html` already dynamically adjusts greetings for Authorized Reps, Staying-on-Current-Plan wording, SAR notices, T-65 cancel-prior reminders, M3P explainers, and the Second-Opinion Promise.)*

---

## 5. Connecting `wrapup.html` to Make.com

You have two options to set the webhook URL in `wrapup.html`:
1. **Runtime (`localStorage` — Best for quick testing):** Open `wrapup.html` → click **Settings** in the top-right header → paste the Make.com Webhook URL → click **Save Settings** → click **Test Webhook**.
2. **Hardcoded Default (Best across multiple devices/browsers):** Edit line ~585 of `wrapup.html`:
   ```js
   const DEFAULT_WEBHOOK_URL = "https://hook.us1.make.com/YOUR_ACTUAL_WEBHOOK_ID";
   ```

### Browser / CORS Note
* Make.com custom webhooks natively respond with CORS headers (`Access-Control-Allow-Origin: *`), so browser `fetch()` calls work from both hosted URLs and local `file://` bookmarks on ChromeOS.
* If any browser security policy blocks `POST` from `file://`, either host `wrapup.html` behind a private URL on the Founders VPS (e.g., behind Basic Auth/Tailscale) or serve it locally.

---

## 6. End-to-End Verification Checklist (Run Before Go-Live)

1. **Test Ping Isolation:** Click **Test Webhook** in `wrapup.html` Settings. Verify green toast appears, Make execution succeeds, and **0 rows** are added to Google Sheets.
2. **Print-Only Audit Log:** Select `Print Only`, enter a dummy client (leave Phone & Email blank), add a note in **Print-Only Private Notes (PHI)**, and click **Log & Send Summary**. Verify:
   * Row appears in `AEP_Meeting_Summaries`.
   * Branch B (Quo) and Branch C (Brevo) do **not** execute.
   * Print-Only PHI text does **not** appear anywhere in the Make execution log or Google Sheet.
3. **Authorized Rep (`Both`) Dual Dispatch:** Set Party = `Authorized Rep / POA`, Delivery = `Both (SMS + Email)`, Recipient = `Both`, using two of Tim's test phone numbers/emails. Verify Iterator sends 2 SMS messages and 2 emails with the Rep-oriented greeting (`"Hi [Rep Name], here is the 2027 Medicare summary we reviewed today for [Client]..."`).
4. **Spouse Clone Flow:** Set Party = `Spouse Manages Both`, enter Spouse Name, click **Save & Clone for Spouse**. Verify Spouse 1 logs with a generated `HH-XXXXXX` `household_group_id`, and Spouse 2 inherits the exact same `household_group_id`, county, contact info, and shared priorities while clearing individual plan/medical fields.
5. **Q1 Pipeline Routing:** Submit a `Medigap + PDP` client marked `Outside Agent / Direct (Free PDP)` + `Likely Insurable (Shop Q1)`, and an `MAPD` client with MOOP `7500` + HIP `Pitched — Call Back Q1`. Verify both populate `AEP_Meeting_Summaries` **and** appear in `Q1_CrossSell_Queue` with `q1_outreach_status = Pending`.

---

## 7. Quick Handoff Tasks for Claude Code (Optional Upgrades)

If handing this folder (`wrapup.html` + `handoff.md`) directly to Claude Code, here are the highest-value optional tasks it can execute immediately:
1. **Add `dispatch_email_body_html`** to the `payload` object in `wrapup.html` (1 line inside `compileAll()`) so Brevo receives the exact rendered HTML email preview without needing a separate Brevo template.
2. **Generate a Make.com Scenario Blueprint JSON** (or configure via Make MCP/API) using the exact modules, filters, and mappings in Section 4.
3. **Post-AEP PostgreSQL Migration Script:** Write a Python/Node import script that reads `AEP_Meeting_Summaries` and `Q1_CrossSell_Queue` into **Founders Portal** PostgreSQL tables using `household_group_id` to link spouses and `pipeline_do_not_repitch_medigap` to set permanent underwriting suppression flags.