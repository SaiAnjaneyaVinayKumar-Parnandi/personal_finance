/**
 * Personal Finance Management System (PFMS)
 * Budget page routes
 *
 * Purpose:
 *     Handles the Budgets pages: the menu, create a budget line, and
 *     view the budget lines of one month.
 *
 * Notes:
 *     This router is mounted in server.js at /budgets, so the paths
 *     here are relative to that prefix: "/" means /budgets and
 *     "/list" means /budgets/list.
 *     The routes never talk to the database; they call the FastAPI backend
 *     through the budget service (services/budget/budget.js).
 *     The create page needs the active categories for its drop-down, and
 *     the list page needs category names to show instead of ids; both come
 *     from the category service (services/category/category.js).
 */

// Express: needed here to create the router.
import ex from "express";

// Calls to the FastAPI budget endpoints.
import {createBudget, getBudgetsByMonth} from "../../services/budget/budget.js"

// Category list, used for the create drop-down and to show category names instead of ids.
import {getAllCategories} from "../../services/category/category.js"

// Router for the Budgets pages; server.js plugs it in at /budgets.
const router = ex.Router();

// Budgets menu: renders views/budget/budgets.ejs with links to each action.
router.get('/',(req,res) => {
    res.render("budget/budgets")
})

// View budget lines of one month: renders views/budget/budgets_list.ejs with the month form,
// and the budget lines when a month and year are given.
router.get('/list',async(req,res)=> {
    // The month and year typed in the form (from the URL), or undefined on first visit.
    const budgetMonth = req.query.budget_month
    const budgetYear = req.query.budget_year

    // Nothing to show yet; filled in below if a month and year were given.
    let budgets = null
    let error = null
    // Lookup: category id -> category name (the page asks it with .get(id)).
    const categories = await getAllCategories();
    const category_names = new Map(categories.map(c => [c.category_id, c.category_name]))
    // Only look up budgets when the form sent both a month and a year.
    if(budgetMonth && budgetYear){
        try{
            // Ask the backend for the budget lines of this month and year.
            budgets= await getBudgetsByMonth(budgetMonth,budgetYear)
        }
        catch(err){
            // A rule was broken (for example the month is not 1 to 12): keep FastAPI's message to show on the page.
            error = err.message
        }
    }
    // Show the page with whatever we have: the budgets, the category names, the error, or none of them.
    res.render("budget/budgets_list",{budgets: budgets, error: error, category_names: category_names})
})

// Create budget: shows the empty form with the active categories in the drop-down.
router.get('/new',async(req,res) => {
    // Get every category, then keep only the active ones for the drop-down (needed again if the form is shown after an error).
    const categories = await getAllCategories()
    const active_categories = categories.filter(c =>c.is_active === true)
    res.render("budget/budgets_new", {error:null, active_categories: active_categories})
})

// Create budget: receives the submitted form and asks the backend to create it.
router.post("/new",async(req,res) => {
    // The form values in the shape the backend expects.
    const budgetData = {
        // The month, year and category id arrive as text, so they are turned into numbers.
        budget_month: Number(req.body.budget_month),
        budget_year: Number(req.body.budget_year),
        category_id: Number(req.body.category_id),
        planned_amount: req.body.planned_amount,
        remarks: req.body.remarks
    };
    // Get every category, then keep only the active ones (needed again if the form is shown after an error).
    const categories = await getAllCategories()
    const active_categories = categories.filter(c =>c.is_active === true)
    try{
        // Ask the backend to create the budget line; it checks the BUD rules.
        const created = await createBudget(budgetData)

        // Success: go to the new month's list page (Post/Redirect/Get).
        res.redirect(`/budgets/list?budget_month=${created.budget_month}&budget_year=${created.budget_year}`)
    }
    catch(err){
        // A rule was broken: show the form again with FastAPI's message.
        res.render("budget/budgets_new",{error: err.message, active_categories: active_categories});
    }
})

// Share the router so server.js can plug it in.
export default router