/**
 * Personal Finance Management System (PFMS)
 * Sub-category service (frontend)
 *
 * Purpose:
 *     Calls the FastAPI sub-category endpoints and returns their data. The
 *     page routes (routes/sub_category/sub_category.js) use these functions;
 *     this file never renders pages and never talks to the database.
 *
 * Notes:
 *     The backend address comes from frontend/.env (API_BASE_URL).
 *     fetch is built into Node, so no HTTP package is needed.
 *     Every sub-category rule (SUB-R1 to SUB-R9) is checked by FastAPI; an
 *     error comes back as FastAPI's message, which starts with the rule id.
 *     The create and move pages also need the list of categories, which
 *     comes from the category service, not from this file.
 */

// Backend address, read from .env, so it is never written in the code.
const API_BASE_URL = process.env.API_BASE_URL;

// Return every sub-category from the backend (GET /sub-categories/).
export async function getAllSubCategories(){
    // Ask the backend for the list of sub-categories.
    const response = await fetch(`${API_BASE_URL}/sub-categories/`)

    // Turn the JSON body into a list of sub-category objects.
    const sub_categories = await response.json()

    // Hand the list back to the caller.
    return sub_categories;
}

// Return one sub-category by id from the backend (GET /sub-categories/{id}).
export async function getSubCategoryById(subCategoryID){
    // Ask the backend for the sub-category with this id.
    const response = await fetch(`${API_BASE_URL}/sub-categories/${subCategoryID}`);

    // Turn the JSON body into one sub-category object.
    const sub_category = await response.json();

    // A 404 (or any error status) means there is no sub-category to return;
    // pass FastAPI's message to the caller instead.
    if (!response.ok){
        throw new Error(sub_category.detail)
    }

    // Hand the sub-category back to the caller.
    return sub_category;
}

// Create a sub-category in the backend (POST /sub-categories/); FastAPI checks the SUB rules.
export async function createSubCategory(subCategoryData){
    // Send the new sub-category to the backend as JSON.
    const response = await fetch(`${API_BASE_URL}/sub-categories/`, {
        method: "POST",
        headers: { "Content-Type": "application/json"},
        body: JSON.stringify(subCategoryData)
    });

    // Turn the JSON body into the new sub-category (or FastAPI's error).
    const created = await response.json();

    // An error status (404, 409 or 422) means a rule was broken;
    // pass FastAPI's message (it starts with the rule id) to the caller.
    if(!response.ok){
        throw new Error(created.detail)
    }

    // Hand the new sub-category (with its sub_category_id) back to the caller.
    return created;
}

// Update a sub-category in the backend (PATCH /sub-categories/<action>); FastAPI checks the SUB rules.
// action is the endpoint after /sub-categories/: "deactivate", "activate", "rename" or "move".
export async function updateSubCategory(action,subCategoryData){
    // Send the changes to the backend as JSON.
    const response = await fetch(`${API_BASE_URL}/sub-categories/${action}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json"},
        body: JSON.stringify(subCategoryData)
    });

    // Turn the JSON body into the updated sub-category (or FastAPI's error).
    const updated = await response.json()

    // An error status (404, 409 or 422) means a rule was broken;
    // pass FastAPI's message (it starts with the rule id) to the caller.
    if(!response.ok){
        throw new Error(updated.detail)
    }

    // Hand the updated sub-category back to the caller.
    return updated
}