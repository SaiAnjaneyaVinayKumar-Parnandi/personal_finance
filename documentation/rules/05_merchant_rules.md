# Merchant rules

Table: finance.merchant (merchant_id, merchant_name, location, is_active)

| ID | Rule | Error |
|----|------|-------|
| MER-R1 | The name and the location are cleaned before they are checked or saved, as in COM-R1: leading and trailing spaces are removed, repeated spaces become one space, and the text is stored in InitCap (each word starts with a capital, also after `-` and `/`), with known abbreviations in capitals (for example `sbi atm` becomes `SBI ATM`). For merchants only, a letter after an apostrophe stays lower case, and a word with an apostrophe is never treated as an abbreviation (`domino's` becomes `Domino's`, `nature's basket` becomes `Nature's Basket`, `it's` stays `It's`). Other modules keep COM-R1 unchanged. | - |
| MER-R2 | The name is required and has 1 to 50 characters after cleaning. It may contain only letters, digits, spaces and the characters - & ' / . ( ) | Validation (422) |
| MER-R3 | The location is optional. An empty or blank location is stored as NULL. When given, it has at most 80 characters after cleaning and may contain only letters, digits, spaces and the characters - & ' / . ( ) | Validation (422) |
| MER-R4 | The name together with the location is unique. Two merchants cannot have the same cleaned name and the same cleaned location. A missing location (NULL) counts as a value: two merchants with the same name and no location are duplicates. The same name is allowed with a different location. The merchant_id identifies a merchant. Enforced by the database (unique constraint, NULLs treated as equal) and checked by the service for a clear message. | Conflict (409) |
| MER-R5 | A new merchant is always Active. | - |
| MER-R6 | A merchant can be deactivated and reactivated. Repeating the same change is a conflict. A merchant that does not exist is not found. | Conflict (409), Not found (404) |
| MER-R7 | A merchant can be renamed, also when inactive. Rename changes only the name; the location stays. The new name follows MER-R1 and MER-R2. Renaming to the name it already has (after cleaning) is a conflict. A rename that makes the name and location equal to another merchant's is a conflict (MER-R4). | Validation (422), Conflict (409), Not found (404) |
| MER-R8 | A merchant's location can be changed, also when inactive. It changes only the location; the name stays. The new location follows MER-R1 and MER-R3 and may be cleared to NULL. Setting the location it already has (after cleaning, including NULL to NULL) is a conflict. A change that makes the name and location equal to another merchant's is a conflict (MER-R4). | Validation (422), Conflict (409), Not found (404) |
| MER-R9 | A merchant can never be deleted or truncated (COM-R2). Deactivate instead, to keep history. Enforced by statement-level triggers (the shared function finance.block_delete_truncate()) and by pf_user having no DELETE or TRUNCATE grant. | Database error |
| MER-R10 | A merchant's name and location can be changed together in one request, also when inactive. The new name follows MER-R1 and MER-R2; the new location follows MER-R1 and MER-R3 and may be cleared to NULL. The request is accepted when at least one of the two changes; if neither changes (after cleaning, including NULL to NULL), it is a conflict. A change that makes the name and location equal to another merchant's is a conflict (MER-R4). | Validation (422), Conflict (409), Not found (404) |

Notes:
- Meaning: a merchant is the place where something is bought or paid for: a shop, a petrol pump, a supermarket, an ATM, or an online merchant (which has no location).
- Examples of stored names: D-Mart, Domino's, 7-Eleven, Srinivas & Sons, Sri Sai Medicals Pvt. Ltd. Example of a precise location: Bandlaguda Jagir (Main Road).
- The apostrophe handling in MER-R1 is specific to Merchant; the shared name helper used by Category and Sub-Category is not changed.
- Digits are allowed in the name and in the location (MER-R2, MER-R3).
- Example of MER-R4: D-Mart in Bandlaguda Jagir and D-Mart in Kukatpally are two merchants; a second D-Mart in Bandlaguda Jagir is a conflict; Amazon with no location twice is a conflict. The comparison is made on the cleaned (InitCap) values, so `d-mart` and `D-MART` are the same merchant.
- Because the name together with the location is unique (MER-R4), the transaction screen should pick merchants from the list rather than add new ones. Writing the location precisely helps tell same-name merchants apart.
- The transaction module must refuse an inactive merchant for a new transaction. This is decided when the transaction module is built.
- Every business-rule error message starts with its rule id (COM-R3), for example "MER-R4: Merchant 'D-Mart' with location 'Bandlaguda Jagir' already exists".
- Project-wide: no PFMS table allows delete or truncate; tables with is_active are deactivated instead.
- Protection (MER-R9) is applied last, after the real data is loaded.
- Editing: rename (MER-R7) and change location (MER-R8) are independent edits; MER-R10 is a third option that changes both in one request.
- Draft updated on 2026-12-17 from the old-project rules (created 2026-11-12); frozen after review.
