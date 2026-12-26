"""
Personal Finance Management System (PFMS)
Application entry point

Purpose:
    Creates the FastAPI application, allows browser-based clients to call it
    (CORS), and registers the routers. Each router turns the exceptions of
    its own feature into HTTP answers.

Notes:
    Run it from the backend folder with: python -m uvicorn app.main:app --reload
    The Node.js frontend calls this API from its server, not from the browser,
    so it does not depend on the CORS setting.
"""

# Third-party imports
# FastAPI creates the application object that the server runs.
from fastapi import FastAPI

# Lets a browser call the API from another address (CORS).
from fastapi.middleware.cors import CORSMiddleware

# Local imports
# Settings, so the application details and CORS address come from .env.
from app.core.config import get_settings

# The routers of each module, registered on the application below.
from app.routers.account.account import router as account_router
from app.routers.budget.budget import router as budget_router
from app.routers.category.category import router as category_router
from app.routers.insurance.insurance import router as insurance_router
from app.routers.merchant.merchant import router as merchant_router
from app.routers.payment_mode.payment_mode import router as payment_mode_router
from app.routers.sub_category.sub_category import router as sub_category_router

# Load the settings once.
SETTINGS = get_settings()

# The application object that Uvicorn serves.
app = FastAPI(
    title=SETTINGS.app_name,
    version=SETTINGS.app_version,
)

# Register each module's endpoints on the application.
app.include_router(account_router)
app.include_router(budget_router)
app.include_router(category_router)
app.include_router(insurance_router)
app.include_router(merchant_router)
app.include_router(payment_mode_router)
app.include_router(sub_category_router)


# Allow browser-based clients to call the backend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=SETTINGS.cors_origins.split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


# A quick check that the application is running.
@app.get("/")
def home():
    """Report that the application is running."""

    # Both values come from the application object, so each lives in one place.
    return {
        "application_name": app.title,
        "application_version": app.version,
        "status": "Running",
    }
