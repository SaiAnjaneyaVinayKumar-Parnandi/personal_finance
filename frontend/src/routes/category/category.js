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
 *     The routes never talk to the database; they call the FastAPI backend
 *     through the category service (services/category/category.js).
 */

// Express: needed here to create the router.
import ex from "express";

// Calls to the FastAPI category endpoints.
import {getAllCategories, getCategoryById, createCategory, updateCategory} from "../../services/category/category.js"

// Router for the Categories pages; server.js plugs it in at /categories.
const router = ex.Router();

// Categories menu: renders views/categories.ejs with links to each action.
router.get('/',(req,res) => {
  res.render("categories")
})

// View all categories: fetches every category and renders views/categories_list.ejs.
router.get('/list', async(req, res) => {
  // Get every category from the backend.
  const categories = await getAllCategories();
  res.render("categories_list",{categories: categories});
})

// Share the router so server.js can plug it in.
export default router