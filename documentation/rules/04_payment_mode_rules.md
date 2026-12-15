# Payment Mode rules (frozen)

Table: finance.payment_mode (payment_mode_id, payment_mode_name, is_active)

| ID | Rule | Error |
|----|------|-------|
| PM-R1 | There are exactly seven payment modes: `UPI`, `Debit Card`, `Credit Card`, `Bank Transaction`, `Bank Transfer`, `Cash`, `Cheque`. They are loaded once with SQL, all Active. | - |
| PM-R2 | The name is unique and not blank. | Database error |
| PM-R3 | A payment mode cannot be created or renamed through the application. No endpoint or page exists for either. | - |
| PM-R4 | A payment mode can be deactivated and reactivated. Deactivating an inactive one, or activating an active one, is refused. | Conflict (409) |
| PM-R5 | A payment mode that is viewed, activated or deactivated must exist. | Not found (404) |
| PM-R6 | A payment mode can never be deleted or truncated (COM-R2); deactivate it instead. | Database error |

Notes:
- Common rules (COM-R1 to COM-R3) are in `00_common_rules.md`.
- COM-R1 (name cleaning) is not used here, because the user never types a payment mode name.
- Meaning of the two bank modes: `Bank Transaction` is paying a credit card bill through the bank application (for example, a bill of 2000 paid from the bank app). `Bank Transfer` is a self transfer between own accounts made through the bank, not through UPI, cheque or any other mode.
- `Credit Card` is a purchase made with the card (for example petrol). The bill that comes later is cleared when it is paid. Paying the card's bill later is a `Bank Transaction`, so one spend is not counted twice by mode.
- PM-R4 refuses a double activate/deactivate, as Account (ACC-R15), Category (CAT-R4) and Sub-Category (SUB-R5) do.
- For the transaction module: a new transaction may only use an active payment mode. Old transactions keep their payment mode after it is deactivated.
