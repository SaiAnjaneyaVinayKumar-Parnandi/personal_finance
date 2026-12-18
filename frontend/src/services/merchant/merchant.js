/**
 * Personal Finance Management System (PFMS)
 * Merchant service (frontend)
 *
 * Purpose:
 *     Calls the FastAPI merchant endpoints and returns their data. The page
 *     routes (routes/merchant/merchant.js) use these functions; this file
 *     never renders pages and never talks to the database.
 *
 * Notes:
 *     The backend address comes from frontend/.env (API_BASE_URL).
 *     fetch is built into Node, so no HTTP package is needed.
 *     Every merchant rule (MER-R1 to MER-R10) is checked by FastAPI; an
 *     error comes back as FastAPI's message, which starts with the rule id.
 *     The location is optional. The route sends a blank location as null, and
 *     clearing a location also needs an explicit null, because the backend
 *     has no default for new_location.
 */

// Backend address, read from .env, so it is never written in the code.
const API_BASE_URL = process.env.API_BASE_URL;

// Return every merchant from the backend (GET /merchants/).
export async function getAllMerchants(){
    // Ask the backend for the list of merchants.
    const response = await fetch(`${API_BASE_URL}/merchants/`)

    // Turn the JSON body into a list of merchant objects.
    const merchants = await response.json()

    // Hand the list back to the caller.
    return merchants
}

// Return one merchant by id from the backend (GET /merchants/{id}).
export async function getMerchantById(merchantID){
    // Ask the backend for the merchant with this id.
    const response = await fetch(`${API_BASE_URL}/merchants/${merchantID}`);

    // Turn the JSON body into one merchant object.
    const merchant = await response.json();

    // A 404 (or any error status) means there is no merchant to return;
    // pass FastAPI's message to the caller instead.
    if (!response.ok){
        throw new Error(merchant.detail)
    }

    // Hand the merchant back to the caller.
    return merchant
}

// Create a merchant in the backend (POST /merchants/); FastAPI checks the MER rules.
export async function createMerchant(merchantData){
    // Send the new merchant to the backend as JSON.
    const response = await fetch(`${API_BASE_URL}/merchants/`, {
        method: "POST",
        headers: { "Content-Type": "application/json"},
        body: JSON.stringify(merchantData)
    });

    // Turn the JSON body into the new merchant (or FastAPI's error).
    const created = await response.json();

    // An error status (409 or 422) means a rule was broken;
    // pass FastAPI's message (it starts with the rule id) to the caller.
    if(!response.ok){
        throw new Error(created.detail)
    }

    // Hand the new merchant (with its merchant_id) back to the caller.
    return created;
}

// Update a merchant in the backend (PATCH /merchants/<action>); FastAPI checks the MER rules.
// action is the endpoint after /merchants/: "deactivate", "activate", "rename",
// "location" or "rename-location".
export async function updateMerchant(action,merchantData){
    // Send the changes to the backend as JSON.
    const response = await fetch(`${API_BASE_URL}/merchants/${action}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json"},
        body: JSON.stringify(merchantData)
    });

    // Turn the JSON body into the updated merchant (or FastAPI's error).
    const updated = await response.json()

    // An error status (404, 409 or 422) means a rule was broken;
    // pass FastAPI's message (it starts with the rule id) to the caller.
    if(!response.ok){
        throw new Error(updated.detail)
    }

    // Hand the updated merchant back to the caller.
    return updated
}