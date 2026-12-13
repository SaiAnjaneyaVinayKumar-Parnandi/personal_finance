/**
 * Personal Finance Management System (PFMS)
 * Category service (frontend)
 *
 * Purpose:
 *     Calls the FastAPI category endpoints and returns their data. The page
 *     routes (routes/category/category.js) use these functions; this file
 *     never renders pages and never talks to the database.
 *
 * Notes:
 *     The backend address comes from frontend/.env (API_BASE_URL).
 *     fetch is built into Node, so no HTTP package is needed.
 *     Every category rule (CAT-R1 to CAT-R7) is checked by FastAPI; an error
 *     comes back as FastAPI's message, which starts with the rule id.
 */

// Backend address, read from .env, so it is never written in the code.
const API_BASE_URL = process.env.API_BASE_URL;

// Return every category from the backend (GET /categories/).
export async function getAllCategories(){
    // Ask the backend for the list of categories.
    const response = await fetch(`${API_BASE_URL}/categories/`)

    // Turn the JSON body into a list of account objects.
    const categories = await response.json()

    // Hand the list back to the caller.
    return categories;
}

// Return one category by id from the backend (GET /categories/{id}).
export async function getCategoryById(categoryID){
    // Ask the backend for the category with this id.
    const response = await fetch(`${API_BASE_URL}/categories/${categoryID}`);

    // Turn the JSON body into one category object.
    const category = await response.json();

    // A 404 (or any error status) means there is no category to return;
    // pass FastAPI's message to the caller instead.
    if (!response.ok){
        throw new Error(category.detail)
    }

    // Hand the category back to the caller.
    return category;
}

// Create a category in the backend (POST /categories/); FastAPI checks the CAT rules.
export async function createCategory(categoryData){
    // Send the new category to the backend as JSON.
    const response = await fetch(`${API_BASE_URL}/categories/`, {
        method: "POST",
        headers: { "Content-Type": "application/json"},
        body: JSON.stringify(categoryData)
    });

    // Turn the JSON body into the new category (or FastAPI's error).
    const created = await response.json();

    // An error status (409 or 422) means a rule was broken;
    // pass FastAPI's message (it starts with the rule id) to the caller.
    if(!response.ok){
        throw new Error(created.detail)
    }

    // Hand the new category (with its category_id) back to the caller.
    return created;
}

// Update a category in the backend (PATCH /categories/<action>); FastAPI checks the CAT rules.
// action is the endpoint after /categories/: "deactivate", "activate" or "rename".
export async function updateCategory(action,categoryData){
    // Send the changes to the backend as JSON.
    const response = await fetch(`${API_BASE_URL}/categories/${action}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json"},
        body: JSON.stringify(categoryData)
    });

    // Turn the JSON body into the updated category (or FastAPI's error).
    const updated = await response.json()

    // An error status (404, 409 or 422) means a rule was broken;
    // pass FastAPI's message (it starts with the rule id) to the caller.
    if(!response.ok){
        throw new Error(updated.detail)
    }

    // Hand the updated category back to the caller.
    return updated
}