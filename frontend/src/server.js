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

// Create the application; routes are attached to it below.
const app = ex()

// Port to listen on, read from .env (PORT), never written in the code.
const port = process.env.PORT

// Home route: a simple check that the frontend server is running.
app.get('/', (req, res) => {
  res.send('PFMS frontend is running');
})

// Start the server and print the port, so the terminal shows where to open it.
app.listen(port, () => {
  console.log(`PFMS frontend running on port ${port}`)
})