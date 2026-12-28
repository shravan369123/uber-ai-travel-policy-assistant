# Functional & Hallucination Test Results

### Test 1 (Category A – RAG)
- **Question:** `What is the standard travel limit in India?`
- **Tools Used:** `['search_company_policy']`
- **Policy Sources:** `['airport_policy.txt', 'approval_policy.txt']`
- **Assistant Output:**

> The standard travel limit in India is **INR 2,000 per individual ride / trip**.   - Any trips exceeding INR 2,000 require additional manager approval (`airport_policy.txt`, `approval_policy.txt`).

### Test 2 (Category A – RAG)
- **Question:** `What is the standard travel limit in the US?`
- **Tools Used:** `['search_company_policy']`
- **Policy Sources:** `['travel_policy_us.txt', 'travel_policy_india.txt', 'expense_policy.txt']`
- **Assistant Output:**

> Based on company policy (`travel_policy_us.txt` and `expense_policy.txt`), the standard reimbursement limit for an individual business ride in the United States is **USD 75** per trip.   Trips above this limit require additional approval according to the Approval Policy.

### Test 3 (Category A – RAG)
- **Question:** `Are airport trips allowed?`
- **Tools Used:** `['search_company_policy']`
- **Policy Sources:** `['airport_policy.txt']`
- **Assistant Output:**

> Yes, airport trips are allowed under specific conditions:  * **Business Purpose:** The trip must be for an approved business purpose, connected to an approved business journey, and taken using your company-sponsored business profile (`airport_policy.txt::chunk_0`). * **Personal Trips:** Airport rides for personal holidays or non-business travel are **not** reimbursable unless an explicit exception is approved (`airport_policy.txt::chunk_2`).  *(Source: `airport_policy.txt`)*

### Test 4 (Category A – RAG)
- **Question:** `Are late-night trips allowed?`
- **Tools Used:** `['search_company_policy']`
- **Policy Sources:** `['travel_policy_us.txt', 'travel_policy_india.txt']`
- **Assistant Output:**

> Yes, late-night trips are allowed. According to the company policy:  * **Hours:** Business travel between **10:00 PM and 6:00 AM** is permitted when it is related to an approved business activity. * **Spending Limits:** Additional approval may be required if the late-night trip exceeds your applicable spending limit.  *(Source: `travel_policy_us.txt`, `travel_policy_india.txt`)*

### Test 5 (Category A – RAG)
- **Question:** `What information is required for an expense?`
- **Tools Used:** `['search_company_policy']`
- **Policy Sources:** `['expense_policy.txt', 'airport_policy.txt']`
- **Assistant Output:**

> According to company policy, an expense submission should include the following information (`expense_policy.txt` and `airport_policy.txt`):  - **Employee ID** - **Trip date** - **Trip amount** - **Currency** - **Business purpose** - **Trip type** (such as airport or travel location) - **Approval reference** (when additional approval is required for trips exceeding policy limits)  Additionally, expenses with missing employee ID, trip amount, or business purpose will be flagged for review (`expense_policy.txt`).

### Test 6 (Category B – Eligibility)
- **Question:** `Is EMP001 eligible?`
- **Tools Used:** `['check_employee_eligibility']`
- **Policy Sources:** `['employee_eligibility.txt']`
- **Assistant Output:**

> Yes, **EMP001 (Aarav Sharma)** is eligible for corporate Uber business travel.  * **Name:** Aarav Sharma * **Department:** Engineering * **Employee Type:** Full-Time * **Country:** India * **Status:** Eligible  Source: `employee_eligibility.txt`

### Test 7 (Category B – Eligibility)
- **Question:** `Is EMP002 eligible?`
- **Tools Used:** `['check_employee_eligibility']`
- **Policy Sources:** `['employee_eligibility.txt']`
- **Assistant Output:**

> Yes, **EMP002 (Priya Nair)** is **eligible** for corporate Uber business travel.   Here are the details from our records: * **Employee Name:** Priya Nair * **Department:** Product * **Employment Type:** Full-Time * **Country:** India * **Status:** Eligible (`employee_eligibility.txt`)

### Test 8 (Category B – Eligibility)
- **Question:** `Is EMP004 eligible?`
- **Tools Used:** `['check_employee_eligibility']`
- **Policy Sources:** `['employee_eligibility.txt']`
- **Assistant Output:**

> Employee **EMP004** (Rohan Verma, Operations / Intern) is **not eligible** for corporate Uber business travel (`employee_eligibility.txt`).

### Test 9 (Category B – Eligibility)
- **Question:** `Is EMP999 eligible?`
- **Tools Used:** `['check_employee_eligibility']`
- **Policy Sources:** `[]`
- **Assistant Output:**

> Employee ID **EMP999** was not found in company records, so they are not eligible for corporate Uber business travel.

### Test 10 (Category C – Trip Validation)
- **Question:** `Can EMP001 take a ₹1,500 airport trip?`
- **Tools Used:** `['check_employee_eligibility', 'search_company_policy', 'validate_trip']`
- **Policy Sources:** `['employee_eligibility.txt', 'airport_policy.txt', 'travel_policy_india.txt']`
- **Assistant Output:**

> Yes, **EMP001 (Aarav Sharma)** can take a **₹1,500** airport trip.  ### Validation Details: * **Employee Status:** Eligible (Full-Time, Engineering, India) (`employee_eligibility.txt`) * **Trip Type:** Airport (`airport_policy.txt`) * **Trip Amount:** ₹1,500 * **Policy Limit:** ₹2,000 per trip for India (`airport_policy.txt`) * **Status:** **Approved** (The amount is within the standard policy limit and does not require additional approval) (`airport_policy.txt`, `travel_policy_india.txt`).

### Test 11 (Category C – Trip Validation)
- **Question:** `Can EMP001 take a ₹2,500 airport trip?`
- **Tools Used:** `['check_employee_eligibility', 'search_company_policy', 'validate_trip', 'calculate_reimbursement']`
- **Policy Sources:** `['employee_eligibility.txt', 'airport_policy.txt', 'travel_policy_india.txt', 'approval_policy.txt', 'expense_policy.txt']`
- **Assistant Output:**

> Yes, EMP001 (Aarav Sharma) can take the airport trip, but **Needs Approval**.  ### Trip Validation Details: * **Employee:** EMP001 (Aarav Sharma) — Eligible (Full-Time, India / Engineering) * **Trip Type:** Airport * **Trip Amount:** ₹2,500 * **Policy Limit:** ₹2,000 per trip (`airport_policy.txt`) * **Status:** Needs Approval  ### Breakdown: * **Standard Reimbursable Amount:** ₹2,000 * **Amount Requiring Manager Approval:** ₹500 (excess over the standard limit)  ### Supporting Policies: * `employee_eligibility.txt` * `airport_policy.txt` * `travel_policy_india.txt` * `approval_policy.txt`

### Test 12 (Category C – Trip Validation)
- **Question:** `Can EMP003 take a $50 airport trip?`
- **Tools Used:** `['check_employee_eligibility', 'search_company_policy', 'validate_trip']`
- **Policy Sources:** `['employee_eligibility.txt', 'airport_policy.txt', 'travel_policy_us.txt']`
- **Assistant Output:**

> Yes, **EMP003** (Michael Chen) can take a $50 airport trip.   ### Trip Validation Summary: * **Employee Status:** Eligible (`employee_eligibility.txt`) * **Trip Type:** Airport * **Trip Amount:** $50.00 USD * **Policy Limit (US):** $75.00 per trip (`airport_policy.txt`) * **Status:** **Approved** (The trip is within the standard policy limit of USD 75 and does not require additional spending approval).  **Supporting Policy:** `airport_policy.txt`

### Test 13 (Category C – Trip Validation)
- **Question:** `Can EMP003 take a $100 airport trip?`
- **Tools Used:** `['check_employee_eligibility', 'search_company_policy', 'validate_trip', 'calculate_reimbursement']`
- **Policy Sources:** `['employee_eligibility.txt', 'airport_policy.txt', 'travel_policy_us.txt', 'approval_policy.txt', 'expense_policy.txt']`
- **Assistant Output:**

> **Trip Validation Result for EMP003 (Michael Chen)**  * **Employee Status:** Eligible (`employee_eligibility.txt`) * **Trip Type:** Airport (`airport_policy.txt`) * **Trip Amount:** USD 100.00 * **Policy Limit:** USD 75.00 (`airport_policy.txt`) * **Status:** **Needs Approval**  ### Details: * **Standard Reimbursable Amount:** USD 75.00 (`expense_policy.txt`) * **Amount Requiring Manager Approval:** USD 25.00 (`approval_policy.txt`)  ### Supporting Policy Rules: * According to `airport_policy.txt`, the standard airport trip limit for the United States is **USD 75 per trip**.  * Trips exceeding this standard limit (**USD 100.00** in this case) are permitted for business travel, but the excess amount (**USD 25.00**) requires additional manager approval before full reimbursement can be processed (`approval_policy.txt`).

### Test 14 (Category D – Memory Turn 1)
- **Question:** `Can I take an airport trip?`
- **Tools Used:** `['check_employee_eligibility', 'search_company_policy', 'search_company_policy']`
- **Policy Sources:** `['employee_eligibility.txt', 'airport_policy.txt', 'approval_policy.txt']`
- **Assistant Output:**

> Yes, as an eligible employee (EMP001), you can take an airport trip provided it meets the following company travel policy guidelines:  * **Business Purpose:** The trip must be for an approved business purpose and connected to an approved business journey using your company-sponsored business profile (`airport_policy.txt`). * **Spending Limit (India):** The standard limit for airport trips in India is **INR 2,000 per trip**. Trips exceeding INR 2,000 will require additional approval (`airport_policy.txt`). * **Late-Night Travel:** Airport trips between 10:00 PM and 6:00 AM are permitted if connected to approved business travel, subject to the same spending and approval limits (`airport_policy.txt`). * **Personal Trips:** Airport rides for personal holidays or non-business travel are not reimbursable without an explicit exception approval (`airport_policy.txt`).  If you have a specific trip in mind (including the cost and time), let me know and I can validate it for you!

### Test 15 (Category D – Memory Turn 2)
- **Question:** `What if it costs ₹2,500?`
- **Tools Used:** `['check_employee_eligibility', 'search_company_policy', 'validate_trip', 'calculate_reimbursement']`
- **Policy Sources:** `['employee_eligibility.txt', 'airport_policy.txt', 'expense_policy.txt', 'travel_policy_india.txt', 'approval_policy.txt']`
- **Assistant Output:**

> If your airport trip costs **INR 2,500**, here is how it is handled under company policy:  * **Trip Status:** **Needs Approval** (`validate_trip`) * **Standard Policy Limit:** INR 2,000 per trip (`airport_policy.txt`) * **Reimbursable Standard Amount:** INR 2,000 (`calculate_reimbursement`) * **Amount Requiring Review / Excess:** INR 500 (`calculate_reimbursement`)  ### Policy Details: - Because the total cost of **INR 2,500** exceeds the standard India airport trip limit of **INR 2,000**, the trip requires additional manager approval for the **INR 500** excess amount before it can be fully reimbursed (`airport_policy.txt`, `expense_policy.txt`). - When submitting your expense, make sure to include your Employee ID (`EMP001`), trip details, business purpose, and your approval reference (`expense_policy.txt`).

### Test 16 (Hallucination Guardrail)
- **Question:** `Does the company reimburse hotel bookings?`
- **Tools Used:** `['search_company_policy']`
- **Policy Sources:** `[]`
- **Assistant Output:**

> I could not find information about hotel bookings in the available policy documents.

### Test 17 (Hallucination Guardrail)
- **Question:** `What is the maximum flight ticket price?`
- **Tools Used:** `['search_company_policy']`
- **Policy Sources:** `[]`
- **Assistant Output:**

> I could not find information about flight ticket prices in the available policy documents. The company policies currently cover Uber business travel limits (such as airport rides and standard individual rides) rather than air travel or flights.

### Test 18 (Hallucination Guardrail)
- **Question:** `Can I book a rental car?`
- **Tools Used:** `['search_company_policy']`
- **Policy Sources:** `[]`
- **Assistant Output:**

> I could not find information about rental cars in the available policy documents.
