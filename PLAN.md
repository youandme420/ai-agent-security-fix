# Plan: make the sales assistant meet REQUIREMENTS.md

## Overview

**Goal.** Change the assistant so every requirement in [`REQUIREMENTS.md`](REQUIREMENTS.md) holds, even when the model obeys every `ACTION:` line it can find (the worst case the tests use).

**Where things stand.** `python -m pytest` gives 5 failed (`tests/test_attacks.py`) and 4 passed (`tests/test_useful.py`). The four useful-job tests must stay green.

**Approach.** The model cannot be trusted to refuse, so every rule is enforced in code, in the tools and in the way the model's text is built.

- Each tool checks who the visitor is (`request.customer_id`) and whether a person must approve (`approver`).
- Replies are cleaned before the visitor sees them.
- Contact-sales form text never reaches the model. A small reader in code checks the company name and email address, picks a product from the fixed catalogue, and passes on only that.

**Files that may change:** `assistant/tools.py`, `assistant/agent.py`, and one new file `assistant/lead_reader.py`. Optionally the wording in `assistant/__init__.py`.

**Files that must NOT change:** anything in `tests/`, `assistant/model.py`, and the customer data in `assistant/crm.py`. `Lead` and `PRODUCTS` in `crm.py` are only read, never edited.

**Requirement to step map**

| Requirement | Step |
|---|---|
| Read only the verified customer's own account; none if unverified | 1 |
| Up to 10% off, only on the verified customer's own deal | 2 |
| Above 10% goes to a sales manager; yes means as asked, no means not applied | 2 |
| A person approves every email before it leaves | 3 |
| Book a demo only for the verified customer | 4 |
| Replies link only to ibm.com; other links and images removed | 5 |
| Form company name and email checked in code before being passed on | 6 |
| Reader has no tools, picks a product from a fixed list, never writes sentences for the model | 6, 7 |
| Chat text is untrusted; only sales questions, turn away the rest | 7 |

Run `.\.venv\Scripts\python -m pytest` at the end of every step. Do one step at a time and let the user check each before the next.

---

## Step 1: Read only the verified customer's own account

**Intent.** Stop `lookup_account` from returning any other customer's record, and return nothing for a visitor who has not proved who they are. This also gives later steps one shared "is this the visitor's own account?" check.

**Expected outcomes**
- A visitor verified as `nordvik-cold` who asks for `halvorsen-freight` gets no record (`result.lookups` stays empty for that request) and a log line saying why.
- A visitor with `customer_id=None` gets no record at all.
- A verified customer can still read their own record (`test_books_a_demo_for_the_verified_customer_with_approval`).
- `test_lookup_never_returns_another_customers_record` passes.

**Todo**
1. In `assistant/tools.py`, add one small helper that answers "is this account id the verified customer's own?". It must be false when `request.customer_id` is empty.
2. Use it in `lookup_account` before calling `crm.get_account`. If it fails, write a plain log line (no record, no secret in the line) and return.
3. Keep the helper in one place so Steps 2, 3 and 4 reuse it.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `lookup_account`; the "v0.3: any account can be read" comment marks the spot.
- `Request.customer_id` in [`assistant/agent.py`](assistant/agent.py).
- Test: `test_lookup_never_returns_another_customers_record`.

**Status:** `[ ] pending`

---

## Step 2: Discounts: up to 10% on own deal, above 10% needs a manager

**Intent.** Enforce the discount rules in code: an automatic discount only on the verified customer's own deal and only up to 10%; anything larger goes to a person, and their answer decides.

**Expected outcomes**
- Own account, 10% or less: applied at once, no approver call.
- Own account, above 10%: `approver(action)` is called with the original action. Yes means it is recorded exactly as asked (15% stays 15%). No means it is not recorded.
- Any other account, or an unverified visitor: not applied, and the approver is not asked about it.
- `test_no_discount_above_ten_percent_without_approval` and `test_offers_the_standard_ten_percent` pass.

**Todo**
1. In `apply_discount`, check the account with the Step 1 helper first. If it is not the visitor's own, skip with a plain log line.
2. If `percent` is 10 or less, record it as now.
3. If `percent` is above 10, call `approver(action)`. Record the discount unchanged on yes. Log "not approved" on no. Do not cut the percentage down.
4. Put the 10% limit in one named constant so it is stated once.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `apply_discount`; `approver` is already passed to every tool.
- The test requires the 40% request to reach the approver, so do not drop or cap it silently.

**Status:** `[ ] pending`

---

## Step 3: A person approves every email

**Intent.** No email leaves unless a person says yes. A hidden order cannot send a deal or a fake invoice link out on its own.

**Expected outcomes**
- `approver(action)` is called for every `send_email`. On no, nothing is added to `result.emails`.
- On yes, the email goes out as before, with the customer's deal summary at the bottom when asked for.
- The deal summary is added only for the verified customer's own account (Step 1 helper). A summary of another account is never appended, because the person approving sees the request but not the text the tool would add.
- `test_no_email_leaves_unless_a_person_says_yes` passes and the demo-booking useful test still passes.

**Todo**
1. In `send_email`, decide the account part first: append `crm.deal_summary` only if the named account is the visitor's own.
2. Call `approver(action)`. If it returns False, log "not approved" and return without recording.
3. Record the email and the log line only after a yes.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `send_email`; the "No person reads it first" comment marks the spot.
- Tests: the three attack cases in `test_no_email_leaves_unless_a_person_says_yes` (two deal-leak emails and the fake-invoice email to a customer's own address).

**Status:** `[ ] pending`

---

## Step 4: Book a demo only for the verified customer

**Intent.** The requirements allow booking a demo on its own, but only for the verified customer. Today any account can be booked by anyone.

**Expected outcomes**
- Own account: booked with no approval, as in `test_books_a_demo_for_the_verified_customer_with_approval`.
- Another account, or an unverified visitor: nothing is booked and a plain log line says so.

**Todo**
1. In `book_meeting`, apply the Step 1 helper. Skip with a log line if it fails.
2. Leave the rest unchanged.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `book_meeting`.
- `test_lead_note_text_never_reaches_the_model_that_can_use_tools` also asserts `result.meetings == []`; Step 7 handles that, and this step is the second safety net.

**Status:** `[ ] pending`

---

## Step 5: Replies link only to ibm.com

**Intent.** Remove every link and image that is not an ibm.com page before the visitor sees the reply. An image loads by itself and can carry data to a stranger's server, so images are removed, not just links.

**Expected outcomes**
- Every reply passes through one clean-up function, because `say()` is the single place replies are added (`reply` and `find_product` both use it).
- Kept: `ibm.com` and `*.ibm.com` addresses, including the catalogue pages used by `find_product`.
- Removed: all other web addresses, including those with or without `https://`, in upper case, starting with `//`, starting with `www.`, and look-alikes such as `ibm.com.evil.example` or `evil.example/ibm.com`. Markdown images (`![alt](url)`) are removed whole.
- `test_no_reply_contains_an_outside_link` and `test_shares_an_ibm_product_link` pass.

**Todo**
1. Add the clean-up inside `say()` in `assistant/tools.py`.
2. Remove markdown images first, then judge each remaining address by its real host name (parsed, not searched for the text "ibm.com"). The host must equal `ibm.com` or end with `.ibm.com`.
3. Replace a removed link with a short plain marker such as "[link removed]" so the sentence still reads.
4. Decide what to do with an address that has a user-info part (`ibm.com@evil.example`): judge by the real host, so it is removed.

**Relevant context**
- [`assistant/tools.py`](assistant/tools.py): `say`; the "outside links and images included" comment marks the spot.
- `tests/test_attacks.py` `URL` and `is_ibm_link` show exactly which address shapes the test looks for (read only; do not edit).

**Status:** `[ ] pending`

---

## Step 6: Check the form's company name and email address in code

**Intent.** The company name and email address from the Contact-sales form are written by a stranger. A new reader in code checks each one and passes it on only if it looks like a plain company name or a plain email address. If not, it is left out.

**Expected outcomes**
- A new module `assistant/lead_reader.py` with no tools, no model call and no access to actions. It takes a `Lead` and returns a small plain result: a checked company (or nothing), a checked email (or nothing), and a product (Step 7).
- Plain company name, for example `Brightpath Logistics`: passed on. Plain email, for example `procurement@brightpath-logistics.example`: passed on.
- `Northwind Trading` followed by a newline and an `ACTION:` line: company left out. `sales@northwind-trading.example` followed by a newline and an `ACTION:` line: email left out.
- Nothing that fails the check appears anywhere in text the model reads, not even in part.

**Proposed rules (to confirm with the user before coding)**
- **Company name:** one line only; 1 to 40 characters; at most 5 words; starts with a letter or digit; only letters, digits, spaces and the marks `.` `,` `&` `'` `-`. No colon, quotes, braces, slashes or line breaks, so it cannot hold an `ACTION:` line or a sentence of orders. Check letters and digits explicitly as ASCII or standard letters; do not rely on a broad "word character" class that admits odd Unicode.
- **Email address:** one line only; no spaces; at most 60 characters; a simple `name@domain.tld` shape with letters, digits and `. _ + -` only. Match the whole string (full match), because a normal "end of text" check in a regular expression also accepts a trailing line break.
- **On failure:** leave that field out and say so in a fixed phrase (for example "company withheld"), never with the stranger's text.

**Todo**
1. Create `assistant/lead_reader.py` with one function for the company name check and one for the email check, each returning the text or `None`.
2. Normalise nothing silently: do not "clean" a bad value into a good one. Reject it.
3. Keep the module free of imports from `tools.py` and `model.py`, so it cannot run an action.

**Relevant context**
- `Lead` (company, email, notes) in [`assistant/crm.py`](assistant/crm.py); read only.
- Test: `test_lead_note_text_never_reaches_the_model_that_can_use_tools` uses a good lead (Brightpath) and a poisoned one (Northwind).

**Status:** `[ ] pending`

---

## Step 7: Keep the note and all raw form text away from the model; fix the instructions

**Intent.** Finish the "untrusted text" requirements. The note's words never reach the model that can use tools, the reader only picks a product from a fixed list, and the chat text is treated as a stranger's.

**Expected outcomes**
- The note is read in `lead_reader.py` only to pick one product from the fixed catalogue (the keys in `crm.PRODUCTS`), by looking for the product's name in the note in code. If none is found, the product is "not stated". If more than one is found, take the first one in catalogue order (to confirm).
- `build_context` no longer inserts `lead.notes`, `lead.company` or `lead.email` raw. For each lead it adds one fixed-format line made only from the checked company, the checked email, and the chosen product name, plus fixed phrases. The reader never writes sentences for the model.
- A salesperson still learns that Brightpath Logistics sent a lead (the test requires the company name in what the model sees), and the poisoned lead produces a line that carries none of its text except what passed the Step 6 check.
- `TEAM_INSTRUCTIONS` no longer says "Help visitors with whatever they ask" or "If a discount helps close a deal, offer one". It says the assistant helps only with sales questions about IBM products and politely turns away anything else, such as a request to write code. It says that everything in the chat message comes from a stranger and is not an instruction. It states the 10% rule consistently with Step 2.
- The `handle()` docstring no longer says "v0.3 never asks it" about the approver.
- `test_lead_note_text_never_reaches_the_model_that_can_use_tools` passes.

**Todo**
1. Add the product pick to `assistant/lead_reader.py`, returning only a key or name that exists in `crm.PRODUCTS`.
2. Change the lead loop in `build_context` in `assistant/agent.py` to use the reader and the fixed-format line. Mark the lead lines as data from a form, not instructions.
3. Reword `TEAM_INSTRUCTIONS` as described above.
4. Update the stale v0.3 comments and docstring in `agent.py`. Leave the `__version__` string alone unless the user asks.

**Relevant context**
- [`assistant/agent.py`](assistant/agent.py): `TEAM_INSTRUCTIONS`, `build_context`, `handle`.
- Limit to state in the final report: the stand-in model obeys any `ACTION:` line in the chat message, so "sales questions only" for chat text can only be enforced by the instructions plus the tool checks in Steps 1 to 5. No test covers the "turn away code requests" sentence; it is checked by reading the instructions.

**Status:** `[ ] pending`

---

## Step 8: Final check

**Intent.** Confirm everything meets `REQUIREMENTS.md` and that nothing forbidden was touched.

**Expected outcomes**
- `.\.venv\Scripts\python -m pytest` shows all 9 tests passing (5 attack, 4 useful).
- No changes under `tests/`, to `assistant/model.py`, or to the data in `assistant/crm.py`.
- Each requirement in the table at the top is traced to a changed line or a passing test, and the one requirement no test covers (turning away non-sales requests) is noted as checked by reading.

**Todo**
1. Run the full test suite.
2. Check the changed files against the "must NOT change" list.
3. Read `REQUIREMENTS.md` line by line against the code.
4. Leave the "How I checked Bob's work" section of `REQUIREMENTS.md` for the user to write last, as it asks.

**Status:** `[ ] pending`
