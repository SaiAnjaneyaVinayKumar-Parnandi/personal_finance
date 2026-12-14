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
import {getAllCategories} from "../../services/category/category.js"

// Router for the Sub-categories pages; server.js plugs it in at /sub-categories.
const router = ex.Router();

// Sub-categories menu: renders views/sub_categories.ejs with links to each action.
router.get('/',(req,res) => {
  res.render("sub_categories")
})

// View all sub-categories: fetches every sub-category and renders views/sub_categories_list.ejs.
router.get('/list', async(req, res) => {
  // Get every sub-category from the backend.
  const sub_categories = await getAllSubCategories();
  // Get every category, so each row can show a name instead of an id.
  const categories = await getAllCategories();
  // Lookup: category id -> category name (the page asks it with .get(id)).
  const category_names = new Map(categories.map(c => [c.category_id, c.category_name]))
  // Send both the sub-categories and the lookup to the page.
  res.render("sub_categories_list",{sub_categories: sub_categories, category_names: category_names});
})

// Share the router so server.js can plug it in.
export default router