# Category rules

Table: finance.category (category_id, category_name, is_active)

| ID | Rule | Error |
|----|------|-------|
| CAT-R1 | The name is cleaned by COM-R1 (trimmed, spaces collapsed, InitCap, abbreviations in capitals). | - |
| CAT-R2 | The name is not blank, has at most 50 characters, and uses only letters, spaces, `/` and `-`. | Validation (422) |
| CAT-R3 | The name is unique after cleaning, so names differing only in case or spacing are duplicates. | Conflict (409) |
| CAT-R4 | A category can be deactivated and reactivated. Deactivating an inactive category, or activating an active one, is refused. | Conflict (409) |
| CAT-R5 | A category can never be deleted or truncated (COM-R2); deactivate it instead. | Database error |
| CAT-R6 | A new category is always Active. | - |
| CAT-R7 | A category can be renamed, whether it is active or inactive. The new name follows CAT-R1, CAT-R2 and CAT-R3. Renaming to the name it already has is a conflict. A category that does not exist is not found. Sub-categories stay linked, because they point to the category id. | Validation (422), Conflict (409), Not found (404) |

Notes:
- Common rules (COM-R1 to COM-R3) are in `00_common_rules.md`.
- Rules about sub-categories under a deactivated category are decided when `sub_category` is built.
- CAT-R4 refuses a double activate/deactivate, as Account does (ACC-R15).
- CAT-R5 migration ids are added once the protection migration exists.