/**
 * Personal Finance Management System (PFMS)
 * Payment mode page routes
 *
 * Purpose:
 *     Handles the Payment modes pages: the menu, list all payment modes,
 *     view one payment mode, and update one (activate or deactivate).
 *
 * Notes:
 *     This router is mounted in server.js at /payment-modes, so the paths
 *     here are relative to that prefix: "/" means /payment-modes and
 *     "/view" means /payment-modes/view.
 *     The routes never talk to the database; they call the FastAPI backend
 *     through the payment mode service (services/payment_mode/payment_mode.js).
 *     There is no create page, because payment modes are fixed (PM-R3).
 */

// Express: needed here to create the router.
import ex from "express";

// Calls to the FastAPI payment-mode endpoints.
import {getAllPaymentModes, getPaymentModeByID, updatePaymentMode} from "../../services/payment_mode/payment_mode.js"

// Router for the Payment-modes pages; server.js plugs it in at /payment-modes.
const router = ex.Router();

// Payment-Modes menu: renders views/payment_mode/payment_modes.ejs with links to each action.
router.get('/',(req,res) => {
  res.render("payment_mode/payment_modes")
})

// View all payment-modes: fetches every payment-mode and renders views/payment_mode/payment_modes_list.ejs.
router.get('/list', async(req, res) => {
    // Get every payment-mode from the backend.
    const payment_modes = await getAllPaymentModes();

    // Send the payment-modes to the page.
    res.render("payment_mode/payment_modes_list",{payment_modes: payment_modes});
})

// View one payment-mode: renders views/payment_mode/payment_modes_view.ejs with the id form,
// and the payment-mode when an id is given.
router.get('/view', async(req, res) => {
    // The id typed in the form (from ?id=... in the URL), or undefined on first visit.
    const paymentModeID = req.query.id;

    // Nothing to show yet; filled in below if an id was given.
    let paymentMode = null;
    let error = null;

    // Only look up a payment-mode when the form sent an id.
    if(paymentModeID){
        try{
            // Ask the backend for this payment-mode.
            paymentMode = await getPaymentModeByID(paymentModeID) 
        }
        catch(err){
            // Not found (or another backend error): keep FastAPI's message to show on the page.
            error = err.message
        }
    }
    // Show the page with whatever we have: the payment-mode, the error, or neither.
    res.render("payment_mode/payment_modes_view",{paymentMode: paymentMode, error: error})
})

// Update payment-mode: shows the status form.
router.get("/update",(req,res) =>{
  res.render("payment_mode/payment_modes_update",{error: null})
})

// Update payment-mode: receives any one form and calls the matching endpoint.
router.post("/update", async (req, res) => {
    // Which button was clicked: "activate" or "deactivate".
    const action = req.body.action

    // Every form sends the payment-mode id; form values arrive as text, so turn it into a number.
    const paymentModeData = {
    payment_mode_id: Number(req.body.payment_mode_id),
  }

  try {
    // Call the endpoint for the clicked button; FastAPI checks the PM rules.
    const updated = await updatePaymentMode(action,paymentModeData)

    // Success: show the payment-mode that was acted on (Post/Redirect/Get).
    res.redirect(`/payment-modes/view?id=${updated.payment_mode_id}`);
  }
  catch(err){
    // A rule was broken: show the Update page again with FastAPI's message.
    res.render("payment_mode/payment_modes_update",{error:err.message})
  }
})

// Share the router so server.js can plug it in.
export default router