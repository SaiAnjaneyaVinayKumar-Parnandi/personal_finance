/**
 * Personal Finance Management System (PFMS)
 * Account service (frontend)
 *
 * Purpose:
 *     Calls the FastAPI account endpoints and returns their data. The page
 *     routes (routes/account/account.js) use these functions; this file never
 *     renders pages and never talks to the database.
 *
 * Notes:
 *     The backend address comes from frontend/.env (API_BASE_URL).
 *     fetch is built into Node, so no HTTP package is needed.
 */

// Backend address, read from .env, so it is never written in the code.
const API_BASE_URL = process.env.API_BASE_URL;


// Return every account from the backend (GET /accounts/).
export async function getAllAccounts() {
    // Ask the backend for the list of accounts.
    const response = await fetch(`${API_BASE_URL}/accounts/`)

    // Turn the JSON body into a list of account objects.
    const accounts = await response.json()

    // Hand the list back to the caller.
    return accounts;
}

// Return one account by id from the backend (GET /accounts/{id}).
export async function getAccountById(accountID){
    // Ask the backend for the account with this id.
    const response = await fetch(`${API_BASE_URL}/accounts/${accountID}`);

    // Turn the JSON body into one account object.
    const account = await response.json();

    // A 404 (or any error status) means there is no account to return;
    // pass FastAPI's message to the caller instead.
    if (!response.ok){
        throw new Error(account.detail)
    }

    // Hand the account back to the caller.
    return account;
}