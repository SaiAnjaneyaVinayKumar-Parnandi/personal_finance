/**
 * Personal Finance Management System (PFMS)
 * Budget service (frontend)
 *
 * Purpose:
 *     Calls the FastAPI budget endpoints and returns their data. The
 *     page routes (routes/budget/budget.js) use these functions;
 *     this file never renders pages and never talks to the database.
 *
 * Notes:
 *     The backend address comes from frontend/.env (API_BASE_URL).
 *     fetch is built into Node, so no HTTP package is needed.
 *     Every budget rule (BUD-R1 to BUD-R11) is checked by FastAPI; an
 *     error comes back as FastAPI's message, which starts with the rule id.
 *     A budget line is never updated or deleted, so there are only
 *     create and view functions here.
 *     The create page also needs the list of categories, which
 *     comes from the category service, not from this file.
 */

// Backend address, read from .env, so it is never written in the code.
const API_BASE_URL = process.env.API_BASE_URL;

// Create a budget in the backend (POST /budgets/); FastAPI checks the BUD rules.
export async function createBudget(budgetData){
    // Send the new budget to the backend as JSON.
    const response = await fetch(`${API_BASE_URL}/budgets/`, {
        method: "POST",
        headers: { "Content-Type": "application/json"},
        body: JSON.stringify(budgetData)
    });

    // Turn the JSON body into the new budget (or FastAPI's error).
    const created = await response.json();

    // An error status (404, 409 or 422) means a rule was broken;
    // pass FastAPI's message (it starts with the rule id) to the caller.
    if(!response.ok){
        throw new Error(created.detail)
    }

    // Hand the new budget (with its budget_id) back to the caller.
    return created;
}

// Return the budget lines of one month from the backend 
// (GET /budgets/?budget_month=..&budget_year=..).
export async function getBudgetsByMonth(budgetMonth,budgetYear){
    // Ask the backend for the budget lines of this month 
    // and year (both go in the URL as query values).
    const response = await fetch(`${API_BASE_URL}/budgets/?budget_month=${budgetMonth}&budget_year=${budgetYear}`)

    // Turn the JSON body into a list of budget objects (or FastAPI's error).
    const budgets = await response.json();

    // An error status (422) means the month was not valid;
    // pass FastAPI's message (it starts with the rule id) to the caller.
    if (!response.ok){
        throw new Error(budgets.detail)
    }

    // Hand the list of budgets back to the caller.
    return budgets
}