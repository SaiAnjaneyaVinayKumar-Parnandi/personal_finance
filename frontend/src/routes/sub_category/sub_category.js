/**
 * Personal Finance Management System (PFMS)
 * Sub-category page routes
 *
 * Purpose:
 *     Handles the Sub-categories pages: the menu, list all sub-categories,
 *     view one sub-category, create a sub-category, and update one
 *     (activate, deactivate, rename and move to another category).
 *
 * Notes:
 *     This router is mounted in server.js at /sub-categories, so the paths
 *     here are relative to that prefix: "/" means /sub-categories and
 *     "/view" means /sub-categories/view.
 *     The routes never talk to the database; they call the FastAPI backend
 *     through the sub-category service (services/sub_category/sub_category.js).
 *     The create and move pages also need the category list, which comes from
 *     the category service (services/category/category.js).
 */

// Express: needed here to create the router.
import ex from "express";

// Calls to the FastAPI sub-category endpoints.
import {getAllSubCategories, getSubCategoryById, createSubCategory, updateSubCategory} from "../../services/sub_category/sub_category.js"

// Category list, used to show the category name instead of its id.
import {getAllCategories, getCategoryById} from "../../services/category/category.js"

// Router for the Sub-categories pages; server.js plugs it in at /sub-categories.
const router = ex.Router();

// Sub-categories menu: renders views/sub_category/sub_categories.ejs with links to each action.
router.get('/',(req,res) => {
  res.render("sub_category/sub_categories")
})

// View all sub-categories: fetches every sub-category and renders views/sub_category/sub_categories_list.ejs.
router.get('/list', async(req, res) => {
  // Get every sub-category from the backend.
  const sub_categories = await getAllSubCategories();
  // Get every category, so each row can show a name instead of an id.
  const categories = await getAllCategories();
  // Lookup: category id -> category name (the page asks it with .get(id)).
  const category_names = new Map(categories.map(c => [c.category_id, c.category_name]))
  // Send both the sub-categories and the lookup to the page.
  res.render("sub_category/sub_categories_list",{sub_categories: sub_categories, category_names: category_names});
})

// View one sub-category: renders views/sub_category/sub_categories_view.ejs with the id form,
// and the sub-category when an id is given.
router.get('/view', async(req, res) => {
  // The id typed in the form (from ?id=... in the URL), or undefined on first visit.
  const subCategoryID = req.query.id;
  
  // Nothing to show yet; filled in below if an id was given.
  let subCategory = null;
  let error = null;
  // Name of the sub-category's category, shown instead of its id.
  let categoryName = null;
  // Only look up a sub-category when the form sent an id.
  if(subCategoryID){
    try{
      // Ask the backend for this sub-category.
      subCategory = await getSubCategoryById(subCategoryID)
      // Ask the backend for its category and keep only the category name.
      categoryName = (await getCategoryById(subCategory.category_id)).category_name
    }
    catch(err){
      // Not found (or another backend error): keep FastAPI's message to show on the page.
      error = err.message
    }
   }
  // Show the page with whatever we have: the sub-category, its category name, the error, or neither.
  res.render("sub_category/sub_categories_view",{subCategory: subCategory,error:error, categoryName:categoryName})
})

// Create sub-category: shows the empty form.
router.get("/new",async(req,res) => {
  // Get every category, then keep only the active ones for the drop-down (needed again if the form is shown after an error).
  const categories = await getAllCategories()
  const active_categories = categories.filter(c =>c.is_active === true)
  res.render("sub_category/sub_categories_new",{error:null, active_categories: active_categories})
})

// Create sub-category: receives the submitted form and asks the backend to create it.
router.post("/new",async(req,res)=>{
  // The form values in the shape the backend expects.
  const subCategoryData = {
    sub_category_name: req.body.sub_category_name,
    // The id arrives as text, so it is turned into a number.
    category_id: Number(req.body.category_id)
  };
  const categories = await getAllCategories()
  const active_categories = categories.filter(c =>c.is_active === true)
  try {
    // Ask the backend to create the sub-category; it checks the SUB rules.
    const created = await createSubCategory(subCategoryData)

    // Success: go to the new sub-category's View page (Post/Redirect/Get).
    res.redirect(`/sub-categories/view?id=${created.sub_category_id}`);
  }
  catch (err){
    // A rule was broken: show the form again with FastAPI's message.
    res.render("sub_category/sub_categories_new", { error: err.message, active_categories:active_categories});
  }
})

// Update sub-category: shows the status, rename and move forms.
router.get("/update",async(req,res) =>{
  const categories = await getAllCategories()
  const active_categories = categories.filter(c =>c.is_active === true)
  res.render("sub_category/sub_categories_update",{error: null,active_categories: active_categories})
})

// Update sub-category: receives any of the four forms and calls the matching endpoint.
router.post("/update", async (req, res) => {
  // Which button was clicked: "activate", "deactivate", "move" or "rename".
  const action = req.body.action

  // Every form sends the sub-category id; form values arrive as text, so turn it into a number.
  const subCategoryData = {
    sub_category_id: Number(req.body.sub_category_id),
  }

  // Get every category, then keep only the active ones for the Move drop-down (needed again if the page is shown after an error).
  const categories = await getAllCategories()
  const active_categories = categories.filter(c =>c.is_active === true)

  // Only the Rename form sends a new name.
  if (req.body.new_sub_category_name) {
    subCategoryData.new_sub_category_name = req.body.new_sub_category_name;
  }
  
  // Only the move form sends to new category.
  if(req.body.new_category_id){
    subCategoryData.new_category_id = Number(req.body.new_category_id);
  }

  try {
    // Call the endpoint for the clicked button; FastAPI checks the SUB rules.
    const updated = await updateSubCategory(action,subCategoryData)

    // Success: show the sub-category that was acted on (Post/Redirect/Get).
    res.redirect(`/sub-categories/view?id=${updated.sub_category_id}`);
  }
  catch(err){
    // A rule was broken: show the Update page again with FastAPI's message.
    res.render("sub_category/sub_categories_update",{error:err.message, active_categories: active_categories})
  }
})

// Share the router so server.js can plug it in.
export default router