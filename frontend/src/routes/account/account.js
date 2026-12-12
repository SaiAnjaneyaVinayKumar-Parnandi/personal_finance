/**
 * Personal Finance Management System (PFMS)
 * Account page routes
 *
 * Purpose:
 *     Handles the Accounts pages: list all accounts, show one account, and
 *     (later) the add, activate, deactivate, salary and type actions.
 *
 * Notes:
 *     This router is mounted in server.js at /accounts, so the paths here are
 *     relative to that prefix: "/" means /accounts and "/:id" means /accounts/5.
 *     The routes never talk to the database; they call the FastAPI backend
 *     through the account service (services/account/account.js).
 */

// Express: needed here to create the router.
import ex from "express";

// Calls to the FastAPI account endpoints.
import {getAllAccounts} from "../../services/account/account.js"

// Router for the Accounts pages; server.js plugs it in at /accounts.
const router = ex.Router();

// Accounts menu: renders views/accounts.ejs with links to each action.
router.get('/',(req,res) => {
  res.render("accounts")
})

// View all accounts: fetches every account and renders views/accounts_list.ejs.
router.get('/list', async(req, res) => {
  // Get every account from the backend.
  const accounts = await getAllAccounts();
  res.render("accounts_list",{accounts: accounts});
})

// Share the router so server.js can plug it in.
export default router