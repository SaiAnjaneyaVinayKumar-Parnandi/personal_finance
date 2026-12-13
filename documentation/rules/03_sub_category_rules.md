# Sub-Category rules

Table: finance.sub_category (sub_category_id, sub_category_name, category_id, is_active)

| ID | Rule | Error |
|----|------|-------|
| SUB-R1 | The name is cleaned by COM-R1 (trimmed, spaces collapsed, InitCap, abbreviations in capitals). | - |
| SUB-R2 | The name is not blank, has at most 50 characters, and uses only letters, spaces, `/` and `-`. | Validation (422) |
| SUB-R3 | A sub-category belongs to an existing category. A sub-category cannot be created under, activated under, or moved to an inactive category. | Not found (404), Conflict (409) |
| SUB-R4 | The name is unique within its category after cleaning; the same name is allowed under different categories. | Conflict (409) |
| SUB-R5 | A sub-category can be deactivated and reactivated. Deactivating an inactive one, or activating an active one, is refused. Its status is independent of its category: deactivating a category does not change its sub-categories. | Conflict (409) |
| SUB-R6 | A sub-category can be renamed, whether it is active or inactive. The new name follows SUB-R1, SUB-R2 and SUB-R4. Renaming to the name it already has is a conflict. | Validation (422), Conflict (409), Not found (404) |
| SUB-R7 | A sub-category can be moved to another category. The target must exist and be active (SUB-R3), must differ from the current category, and the name must be unique there (SUB-R4). | Not found (404), Conflict (409) |
| SUB-R8 | A sub-category can never be deleted or truncated (COM-R2); deactivate it instead. | Database error |
| SUB-R9 | A new sub-category is always Active. | - |

Notes:
- Common rules (COM-R1 to COM-R3) are in `00_common_rules.md`.
- SUB-R5: status is independent, so reactivating a category restores nothing and loses nothing; each sub-category keeps the status it had.
- For the transaction module: a transaction may only use an active sub-category whose category is also active.
- For the transaction module: transactions store both category_id and sub_category_id. When a sub-category moves (SUB-R7), how its existing transactions are kept consistent is decided there.