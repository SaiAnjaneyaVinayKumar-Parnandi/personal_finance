# Category rules

Table: finance.category (category_id, category_name, is_active)

| ID | Rule | Error |
|----|------|-------|
| CAT-R1 | The name is trimmed and extra spaces are collapsed to one. It is stored in InitCap: each word starts with a capital, also after `-` and `/` (`e-commerce` → `E-Commerce`). Words in the known-abbreviation list are stored in capitals (`home loan emi` → `Home Loan EMI`). | - |
| CAT-R2 | The name is not blank, has at most 50 characters, and uses only letters, spaces, `/` and `-`. | Validation (422) |
| CAT-R3 | The name is unique after cleaning, so names differing only in case or spacing are duplicates. | Conflict (409) |
| CAT-R4 | A category can be deactivated and reactivated. Deactivating an inactive category, or activating an active one, is refused. | Conflict (409) |
| CAT-R5 | A category can never be deleted or truncated; deactivate it instead, to keep history. pf_user has no DELETE privilege, and triggers block DELETE and TRUNCATE for every role. | Database error |
| CAT-R6 | A new category is always Active. | - |
| CAT-R7 | A category can be renamed, whether it is active or inactive. The new name follows CAT-R1, CAT-R2 and CAT-R3. Renaming to the name it already has is a conflict. A category that does not exist is not found. Sub-categories stay linked, because they point to the category id. | Validation (422), Conflict (409), Not found (404) |

Known abbreviations (stored in capitals): EMI.
The list lives in one shared backend module, so Category, Sub-Category and Merchant use the same list.

Notes:
- Rules about sub-categories under a deactivated category are decided when `sub_category` is built.
- CAT-R4 now refuses a double activate/deactivate, as Account does (ACC-R15).
- CAT-R5 migration ids are added once the protection migration exists.