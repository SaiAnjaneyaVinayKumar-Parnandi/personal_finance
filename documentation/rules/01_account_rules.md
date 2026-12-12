# Account business rules (frozen)

Module: Account. Table: `finance.account`.
Rule ids ACC-R1 to ACC-R14 are used in the code, the tests and the test sheet.
Error types: Validation = the input is wrong on its own (422). Conflict = the request clashes with the current data (409). NotFound = the id does not exist (404).

| ID | Rule | Enforced by | Error |
|----|------|-------------|-------|
| ACC-R1 | After setup, exactly one account holds the Primary and Salary status. | Service, partial unique index | Conflict |
| ACC-R2 | The Primary and Salary account must always be Active. | Service, CHECK `ck_account_salary_account_active` | Conflict |
| ACC-R3 | Deactivating the Primary and Salary account needs a replacement. The status moves to it and the old account loses both flags. | Service | Conflict |
| ACC-R4 | An inactive account cannot be given the Primary and Salary status. | Service | Conflict |
| ACC-R5 | The account name is trimmed, extra spaces are collapsed, and it is stored in UPPER case. It cannot be blank, can contain only letters and spaces, and is at most 18 characters. | Service | Validation |
| ACC-R6 | The account name must be unique after cleaning. | Service, unique constraint | Conflict |
| ACC-R7 | The account type must be a defined value (Savings, Physical Cash). | Schema, native enum | Validation |
| ACC-R8 | A new account is always created Active. | Service, database default | n/a |
| ACC-R9 | A new account cannot be created as the holder if a holder already exists. Creation never moves the status. | Service, partial unique index | Conflict |
| ACC-R10 | Primary and Salary are always equal and move together as one unit. A request with only one of them is rejected. | Service, CHECK `ck_account_primary_equals_salary` | Validation |
| ACC-R11 | A replacement account must exist, differ from the account being changed, be Active, and not already hold the status. | Service | NotFound / Conflict |
| ACC-R12 | During initial setup the Primary and Salary requirement may stay unmet while accounts are created. | Service | n/a |
| ACC-R13 | Setup is complete only when exactly one Active account holds Primary and Salary. This is read from the data; there is no stored flag. | Service | Conflict |
| ACC-R14 | At least one account must stay Active after setup. | Service | Conflict |
| ACC-R15 | An inactive account cannot be deactivated again, and an active account cannot be activated again. | Service | Conflict |
| ACC-R16 | Only the account that holds the Primary and Salary status can give it up. | Service | Conflict |

## Notes
- Two ways to change the holder: deactivating the holder moves the status and makes it inactive; `/salary/deactivate` moves only the flags and the old holder stays Active.
- ACC-R14 cannot be reached through the API while a holder exists, because the holder is always Active. It is tested directly in Pytest.
- Test cases for each rule: `documentation/testcases/Account_Test_Cases.xlsx`.