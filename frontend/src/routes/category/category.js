/**
 * Personal Finance Management System (PFMS)
 * Category page routes
 *
 * Purpose:
 *     Handles the Categories pages: the menu, list all categories, view one
 *     category, create a category, and update one (activate, deactivate
 *     and rename).
 *
 * Notes:
 *     This router is mounted in server.js at /categories, so the paths here
 *     are relative to that prefix: "/" means /categories and "/view" means
 *     /categories/view.
 *     The pages are in views/category/, so every res.render name starts with
 *     "category/". Redirects are URLs (not view names), so they do not.
 *     The routes never talk to the database; they call the FastAPI backend
 *     through the category service (services/category/category.js).
 */

// Express: needed here to create the router.
import ex from "express";

// Calls to the FastAPI category endpoints.
import {getAllCategories, getCategoryById, createCategory, updateCategory} from "../../services/category/category.js"

// Router for the Categories pages; server.js plugs it in at /categories.
const router = ex.Router();

// Categories menu: renders views/category/categories.ejs with links to each action.
router.get('/',(req,res) => {
  res.render("category/categories")
})

// View all categories: fetches every category and renders views/category/categories_list.ejs.
router.get('/list', async(req, res) => {
  // Get every category from the backend.
  const categories = await getAllCategories();
  res.render("category/categories_list",{categories: categories});
})

// View one category: shows the id form, and the category when an id is given.
router.get('/view', async(req, res) => {
  // The id typed in the form (from ?id=... in the URL), or undefined on first visit.
  const categoryID = req.query.id;
  // Nothing to show yet; filled in below if an id was given.
  let category = null;
  let error = null;
  // Only look up a category when the form sent an id.
  if(categoryID){
    try{
      // Ask the backend for this category.
      category = await getCategoryById(categoryID);
    }
    catch(err){
      // Not found (or another backend error): keep FastAPI's message to show on the page.
      error = err.message
    }
  }
  // Show the page with whatever we have: the category, the error, or neither.
  res.render("category/categories_view",{category: category,error:error})
})

// Create category: shows the empty form.
router.get("/new",(req,res) => {
  res.render("category/categories_new",{error:null})
})

// Create category: receives the submitted form and asks the backend to create it.
router.post("/new",async(req,res)=>{
  // The form value in the shape the backend expects.
  const categoryData = {
    category_name: req.body.category_name,
   };
  try {
    // Ask the backend to create the category; it checks the CAT rules.
    const created = await createCategory(categoryData)

    // Success: go to the new category's View page (Post/Redirect/Get).
    res.redirect(`/categories/view?id=${created.category_id}`);
  }
  catch (err){
    // A rule was broken: show the form again with FastAPI's message.
    res.render("category/categories_new", { error: err.message });
  }
})

// Update category: shows the status and rename forms.
router.get("/update",(req,res) =>{
  res.render("category/categories_update",{error: null})
})

// Update category: receives any of the two forms and calls the matching endpoint.
router.post("/update", async (req, res) => {
  // Which button was clicked: "activate", "deactivate" or "rename".
  const action = req.body.action

  // Every form sends the category id; form values arrive as text, so turn it into a number.
  const categoryData = {category_id: Number(req.body.category_id)}
 
  // Only the Rename form sends a new name.
  if (req.body.new_category_name) {
    categoryData.new_category_name = req.body.new_category_name;
  }
  
  try {
    // Call the endpoint for the clicked button; FastAPI checks the CAT rules.
    const updated = await updateCategory(action,categoryData)

    // Success: show the category that was acted on (Post/Redirect/Get).
    res.redirect(`/categories/view?id=${updated.category_id}`);
  }
  catch(err){
    // A rule was broken: show the Update page again with FastAPI's message.
    res.render("category/categories_update",{error:err.message})
  }
})

// Share the router so server.js can plug it in.
export default router