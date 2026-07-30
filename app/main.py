import logging
import os
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from dotenv import load_dotenv

from app.routes import router

# Load environment variables
load_dotenv()

# Configure Logging
log_level_str = os.getenv("LOG_LEVEL", "INFO").upper()
log_level = getattr(logging, log_level_str, logging.INFO)

logging.basicConfig(
    level=log_level,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("document_agent.main")

# Initialize FastAPI App
app = FastAPI(
    title="Autonomous AI Document Generation Agent",
    description=(
        "FastAPI backend for an autonomous agent that generates professional MS Word (.docx) "
        "documents from natural language requests, plans sections dynamically, and runs a "
        "self-reflection repair loop to guarantee quality."
    ),
    version="1.0.0"
)

# Include core agent routes
app.include_router(router)

@app.get("/", include_in_schema=False)
async def root_redirect():
    """Redirect root to API documentation."""
    return RedirectResponse(url="/docs")

@app.get("/health", tags=["Health"])
async def health_check():
    """Simple health check endpoint."""
    provider = os.getenv("LLM_PROVIDER", "groq")
    return {
        "status": "healthy",
        "llm_provider": provider,
        "groq_configured": bool(os.getenv("GROQ_API_KEY")),
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY"))
    }

if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("PORT", "8000"))
    host = os.getenv("HOST", "127.0.0.1")
    
    logger.info(f"Starting server on http://{host}:{port}")
    uvicorn.run("app.main:app", host=host, port=port, reload=True)
