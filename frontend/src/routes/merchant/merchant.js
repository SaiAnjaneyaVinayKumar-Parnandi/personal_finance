/**
 * Personal Finance Management System (PFMS)
 * Merchant page routes
 *
 * Purpose:
 *     Handles the Merchants pages: the menu, list all merchants, view one
 *     merchant, create a merchant (the location is optional), and update one
 *     (activate, deactivate, rename, change location, or change both).
 *
 * Notes:
 *     This router is mounted in server.js at /merchants, so the paths here
 *     are relative to that prefix: "/" means /merchants and "/view" means
 *     /merchants/view.
 *     The routes never talk to the database; they call the FastAPI backend
 *     through the merchant service (services/merchant/merchant.js).
 *     A blank location typed in the Create form is sent as empty text and the
 *     backend stores it as NULL (rule MER-R3). On the Update page a blank
 *     location is sent as null, which clears the location.
 */

// Express: needed here to create the router.
import ex from "express";

// Calls to the FastAPI merchant endpoints.
import {getAllMerchants, getMerchantById, createMerchant, updateMerchant} from "../../services/merchant/merchant.js"

// Router for the merchant pages; server.js plugs it in at /merchants.
const router = ex.Router();

// Merchants menu: renders views/merchant/merchants.ejs with links to each action.
router.get('/',(req,res) => {
  res.render("merchant/merchants")
})

// View all merchants: fetches every merchant and renders views/merchant/merchants_list.ejs.
router.get('/list', async(req, res) => {
    // Get every merchant from the backend.
    const merchants = await getAllMerchants()

    // Send the merchants to the page.
    res.render("merchant/merchants_list",{merchants: merchants})
})

// View one merchant: renders views/merchant/merchants_view.ejs with the id form,
// and the merchant when an id is given.
router.get('/view', async(req, res) => {
    // The id typed in the form (from ?id=... in the URL), or undefined on first visit.
    const merchantID = req.query.id;

    // Nothing to show yet; filled in below if an id was given.
    let merchant = null
    let error = null

    // Only look up a merchant when the form sent an id.
    if(merchantID){
        try{
            // Ask the backend for this merchant.
            merchant = await getMerchantById(merchantID)
        }
        catch(err){
            // Not found (or another backend error): keep FastAPI's message to show on the page.
            error = err.message
        }
    }
    // Show the page with whatever we have: the merchant, the error, or neither.
    res.render("merchant/merchants_view",{merchant: merchant,error:error})
})

// Create merchant: shows the empty form.
router.get("/new",async(req,res) => {
    res.render("merchant/merchants_new",{error:null})
})

// Create merchant: receives the submitted form and asks the backend to create it.
router.post("/new",async(req,res)=>{
    // The form value in the shape the backend expects.
    const merchantData = {
        merchant_name: req.body.merchant_name,
        location: req.body.location,
    };
    try{
        // Ask the backend to create the merchant; it checks the MER rules.
        const created = await createMerchant(merchantData)

        // Success: go to the new merchant's View page (Post/Redirect/Get).
        res.redirect(`/merchants/view?id=${created.merchant_id}`);
    }
    catch(err){
        // A rule was broken: show the form again with FastAPI's message.
        res.render("merchant/merchants_new", { error: err.message })
    }
})

// Update merchant: shows the empty update form (ID, action, new name, new location).
router.get("/update",async(req,res) =>{
   res.render("merchant/merchants_update",{error: null})
})

// Update merchant: receives the submitted form and sends the chosen action to the backend.
router.post("/update", async (req, res) => {
  // The action chosen in the form: "activate", "deactivate", "rename", "location" or "rename-location".
  const action = req.body.action

  // Every action needs the merchant id; form values arrive as text, so turn it into a number.
  const merchantData = {
    merchant_id: Number(req.body.merchant_id),
  }

  // The new name is sent only when the box is filled in (used by "rename" and "rename-location").
  if (req.body.new_merchant_name){
    merchantData.new_merchant_name = req.body.new_merchant_name;
  }

  // The location is sent only for "location" and "rename-location";
  // a blank box means clear it, so send null.
  if (action === "location" || action === "rename-location"){
    if (req.body.new_location === ""){
        merchantData.new_location = null
    }
    else if (req.body.new_location){
        merchantData.new_location = req.body.new_location
    }
  }
  try{
    // Call the endpoint for the chosen action; FastAPI checks the MER rules.
    const updated = await updateMerchant(action, merchantData)

    // Success: show the merchant that was acted on (Post/Redirect/Get).
    res.redirect(`/merchants/view?id=${updated.merchant_id}`);
  }
  catch(err){
    // A rule was broken: show the Update page again with FastAPI's message.
    res.render("merchant/merchants_update",{error:err.message})
  }
})


// Share the router so server.js can plug it in.
export default router