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
 *     relative to that prefix: "/" means /accounts and "/view" means /accounts/view.
 *     The routes never talk to the database; they call the FastAPI backend
 *     through the account service (services/account/account.js).
 */

// Express: needed here to create the router.
import ex from "express";

// Calls to the FastAPI account endpoints.
import {getAllAccounts, getAccountById} from "../../services/account/account.js"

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

// View one account: shows the id form, and the account when an id is given.
router.get('/view', async(req, res) => {
  // The id typed in the form (from ?id=... in the URL), or undefined on first visit.
  const accountID = req.query.id;
  // Nothing to show yet; filled in below if an id was given.
  let account = null;
  let error = null;
  // Only look up an account when the form sent an id.
  if(accountID){
    try{
      // Ask the backend for this account.
      account = await getAccountById(accountID);
    }
    catch(err){
      // Not found (or another backend error): keep FastAPI's message to show on the page.
      error = err.message
    }
  }
  // Show the page with whatever we have: the account, the error, or neither.
  res.render("accounts_view",{account: account,error:error})
})

// Share the router so server.js can plug it in.
export default router