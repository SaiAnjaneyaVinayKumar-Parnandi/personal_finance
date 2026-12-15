/**
 * Personal Finance Management System (PFMS)
 * Account page routes
 *
 * Purpose:
 *     Handles the Accounts pages: the menu, list all accounts, view one
 *     account, create an account, and update one (activate, deactivate,
 *     salary status and type).
 *
 * Notes:
 *     This router is mounted in server.js at /accounts, so the paths here are
 *     relative to that prefix: "/" means /accounts and "/view" means /accounts/view.
 *     The pages are in views/account/, so every res.render name starts with
 *     "account/". Redirects are URLs (not view names), so they do not.
 *     The routes never talk to the database; they call the FastAPI backend
 *     through the account service (services/account/account.js).
 */

// Express: needed here to create the router.
import ex from "express";

// Calls to the FastAPI account endpoints.
import {getAllAccounts, getAccountById, createAccount, updateAccount} from "../../services/account/account.js"

// Router for the Accounts pages; server.js plugs it in at /accounts.
const router = ex.Router();

// Accounts menu: renders views/account/accounts.ejs with links to each action.
router.get('/',(req,res) => {
  res.render("account/accounts")
})

// View all accounts: fetches every account and renders views/account/accounts_list.ejs.
router.get('/list', async(req, res) => {
  // Get every account from the backend.
  const accounts = await getAllAccounts();
  res.render("account/accounts_list",{accounts: accounts});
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
  res.render("account/accounts_view",{account: account,error:error})
})

// Create account: shows the empty form.
router.get("/new",(req,res) => {
  res.render("account/accounts_new",{error:null})
})

// Create account: receives the submitted form and asks the backend to create it.
router.post("/new",async(req,res)=>{
  // The form values in the shape the backend expects; a ticked box sends "on".
  const accountData = {
    account_name: req.body.account_name,
    account_type: req.body.account_type,
    is_primary: req.body.is_primary === "on",
    is_salary_account: req.body.is_salary_account === "on",
  };
  try {
    // Ask the backend to create the account; it checks the ACC rules.
    const created = await createAccount(accountData)

    // Success: go to the new account's View page (Post/Redirect/Get).
    res.redirect(`/accounts/view?id=${created.account_id}`);
  }
  catch (err){
    // A rule was broken: show the form again with FastAPI's message.
    res.render("account/accounts_new", { error: err.message });
  }
})

// Update account: shows the status, salary and type forms.
router.get("/update",(req,res) =>{
  res.render("account/accounts_update",{error: null})
})

// Update account: receives any of the three forms and calls the matching endpoint.
router.post("/update", async (req, res) => {
  // Which button was clicked: "activate", "deactivate", "salary/activate", "salary/deactivate" or "type".
  const action = req.body.action

  // Every form sends the account id; form values arrive as text, so turn it into a number.
  const accountData = {account_id: Number(req.body.account_id)}

  // Only send a replacement id when one was typed (needed when moving the status).
  if (req.body.replacement_account_id) {
    accountData.replacement_account_id = Number(req.body.replacement_account_id);
  }
  // Only the Type form sends a type.
  if (req.body.account_type) {
    accountData.account_type = req.body.account_type;
  }
  try {
    // Call the endpoint for the clicked button; FastAPI checks the ACC rules.
    const updated = await updateAccount(action,accountData)

    // Success: show the account that was acted on (Post/Redirect/Get).
    res.redirect(`/accounts/view?id=${updated.account_id}`);
  }
  catch(err){
    // A rule was broken: show the Update page again with FastAPI's message.
    res.render("account/accounts_update",{error:err.message})
  }
})

// Share the router so server.js can plug it in.
export default router