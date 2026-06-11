import os
from fastapi import FastAPI, Request, status
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError

from app.core.config import settings
from app.api.v1.router import api_router

# Initialize FastAPI application
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="ContextCompress is an engineered, high-performance API for prompt compression.",
    version=settings.VERSION,
)

# Set up CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global validation exception handler to format error messages cleanly
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Formats validation errors into a clean, human-readable details message."""
    errors = exc.errors()
    # Extract the error messages
    details = []
    for error in errors:
        loc = " -> ".join(str(l) for l in error.get("loc", []))
        msg = error.get("msg", "Invalid value")
        details.append(f"{loc}: {msg}")
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": "; ".join(details)}
    )

# Include the API router
app.include_router(api_router, prefix=settings.API_V1_STR)

# Cache index.html content at startup
static_dir = os.path.dirname(os.path.abspath(__file__))
index_html_path = os.path.join(static_dir, "static", "index.html")

index_html_content = ""
if os.path.exists(index_html_path):
    with open(index_html_path, "r", encoding="utf-8") as f:
        index_html_content = f.read()

@app.get("/", response_class=HTMLResponse, tags=["UI"])
async def serve_dashboard():
    """Serves the BMW M-inspired dashboard test interface."""
    # Attempt to reload if empty (fallback)
    global index_html_content
    if not index_html_content and os.path.exists(index_html_path):
        with open(index_html_path, "r", encoding="utf-8") as f:
            index_html_content = f.read()
            
    if index_html_content:
        return HTMLResponse(content=index_html_content, status_code=status.HTTP_200_OK)
    
    # Simple backup layout if the file is missing
    return HTMLResponse(
        content="<h1>ContextCompress API is running. UI file static/index.html is missing.</h1>",
        status_code=status.HTTP_404_NOT_FOUND
    )

@app.get("/health", status_code=status.HTTP_200_OK, tags=["Health"])
async def health_check():
    """Simple health check endpoint for monitoring."""
    return {"status": "healthy", "service": settings.PROJECT_NAME, "version": settings.VERSION}
