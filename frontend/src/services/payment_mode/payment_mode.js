/**
 * Personal Finance Management System (PFMS)
 * Payment mode service (frontend)
 *
 * Purpose:
 *     Calls the FastAPI payment mode endpoints and returns their data. The
 *     page routes (routes/payment_mode/payment_mode.js) use these functions;
 *     this file never renders pages and never talks to the database.
 *
 * Notes:
 *     The backend address comes from frontend/.env (API_BASE_URL).
 *     fetch is built into Node, so no HTTP package is needed.
 *     Every payment mode rule (PM-R1 to PM-R6) is checked by FastAPI; an
 *     error comes back as FastAPI's message, which starts with the rule id.
 *     There is no create or rename function, because payment modes are
 *     fixed (PM-R3). The only change is activate or deactivate (PM-R4).
 */

// Backend address, read from .env, so it is never written in the code.
const API_BASE_URL = process.env.API_BASE_URL;

// Return every payment-mode from the backend (GET /payment-modes/).
export async function getAllPaymentModes(){
    // Ask the backend for the list of payment-modes.
    const response = await fetch(`${API_BASE_URL}/payment-modes/`)

    // Turn the JSON body into a list of payment-mode objects.
    const payment_modes = await response.json()

    // Hand the list back to the caller.
    return payment_modes;
}

// Return one payment-mode by id from the backend (GET /payment-modes/{id}).
export async function getPaymentModeByID(paymentModeID){
    // Ask the backend for the payment-mode with this id.
    const response = await fetch(`${API_BASE_URL}/payment-modes/${paymentModeID}`);

    // Turn the JSON body into one payment-mode object.
    const payment_mode = await response.json();

    // A 404 (or any error status) means there is no payment-mode to return;
    // pass FastAPI's message to the caller instead.
    if (!response.ok){
        throw new Error(payment_mode.detail)
    }

    // Hand the payment-mode back to the caller.
    return payment_mode;
}

// Update a payment-mode in the backend (PATCH /payment-modes/<action>); FastAPI checks the PM rules.
// action is the endpoint after /payment-modes/: "deactivate", "activate".
export async function updatePaymentMode(action,paymentModeData){
    // Send the changes to the backend as JSON.
    const response = await fetch(`${API_BASE_URL}/payment-modes/${action}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json"},
        body: JSON.stringify(paymentModeData)
    });

    // Turn the JSON body into the updated payment-mode (or FastAPI's error).
    const updated = await response.json()

    // An error status (404, 409 or 422) means a rule was broken;
    // pass FastAPI's message (it starts with the rule id) to the caller.
    if(!response.ok){
        throw new Error(updated.detail)
    }

    // Hand the updated payment-mode back to the caller.
    return updated
}