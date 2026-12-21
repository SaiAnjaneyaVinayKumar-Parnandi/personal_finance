# Common rules

Rules that apply to every PFMS module. Module rule files refer to these ids
instead of repeating them.

| ID | Rule | Error |
|----|------|-------|
| COM-R1 | A name typed by the user is trimmed, extra spaces are collapsed to one, and it is stored in InitCap: each word starts with a capital, also after `-` and `/` (`e-commerce` → `E-Commerce`). Words in the known-abbreviation list are stored in capitals, wherever they appear (`home loan emi` → `Home Loan EMI`, `emi/loan` → `EMI/Loan`). | - |
| COM-R2 | No row in any PFMS table is ever deleted or truncated. Tables with `is_active` are deactivated instead, to keep history. pf_user is not granted DELETE or TRUNCATE, and triggers block both for every role, including the owner. | Database error |
| COM-R3 | Every business-rule error message starts with its rule id (for example `CAT-R3: ...`), so an error points straight to its rule and its test cases. | - |

Known abbreviations (stored in capitals): EMI, LIC, SIP, HDFC, SBI, IPPB, DTH, SMS, IT, FD, MF, RD, OTT, ATM, HP, TGSPDCL, HMWSSB, PLIC, AIA.
The list and the cleaning live in one shared backend module: `backend/app/helpers/names.py`.

Notes:
- Account names are stored in UPPER case (ACC-R5), because they are bank abbreviations (HDFC, SBI, IPPB); COM-R1 applies to the other modules.
- Account's own rules (ACC-R5 and its delete protection) keep their ids, because Account was frozen first.
- An abbreviation matches a whole word only, in any case: `it refund` → `IT Refund`, but `emily` stays `Emily`. To add a word, add it to the list in `names.py` and a case to `tests/test_names.py`.