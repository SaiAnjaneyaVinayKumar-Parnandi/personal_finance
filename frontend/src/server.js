/**
 * Personal Finance Management System (PFMS)
 * Frontend server
 *
 * Purpose:
 *     Starts the Express server that serves the PFMS pages. Later it will
 *     call the FastAPI backend and render the results with EJS.
 *
 * Notes:
 *     Settings come from frontend/.env, loaded by Node itself
 *     (--env-file in the npm scripts), so no package is needed for them.
 */

// Express: the web framework that receives requests and sends responses.
import ex from "express";

// Page routes for each module (mounted below).
import accountRouter from "./routes/account/account.js"
import budgetRouter from "./routes/budget/budget.js"
import categoryRouter from "./routes/category/category.js"
import merchantRouter from "./routes/merchant/merchant.js"
import paymentModeRouter from "./routes/payment_mode/payment_mode.js"
import subCategoryRouter from "./routes/sub_category/sub_category.js"

// Create the application; routes are attached to it below.
const app = ex()

// Port to listen on, read from .env (PORT), never written in the code.
const port = process.env.PORT

// Templates are EJS files, read from the views folder (Express's default).
app.set("view engine", "ejs")

// Read submitted form data into req.body (for the POST forms).
app.use(ex.urlencoded({ extended: false }));

// Home page: renders views/home.ejs with links to the reference pages.
app.get('/', (req, res) => {
  res.render("home");
})

// Accounts pages: every route in accountRouter starts with /accounts.
app.use("/accounts", accountRouter)

// Categories pages: every route in categoryRouter starts with /categories.
app.use("/categories",categoryRouter)

// Sub-categories pages: every route in subCategoryRouter starts with /sub-categories.
app.use("/sub-categories",subCategoryRouter)

// Payment-Modes pages: every route in paymentModeRouter starts with /payment-modes.
app.use("/payment-modes",paymentModeRouter)

// Merchants pages: every route in merchantRouter starts with /merchants.
app.use("/merchants",merchantRouter)

// Budgets pages: every route in budgetRouter starts with /budgets.
app.use("/budgets", budgetRouter)

// Start the server and print the port, so the terminal shows where to open it.
app.listen(port, () => {
  console.log(`PFMS frontend running on port ${port}`)
})