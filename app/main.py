import os
from fastapi import FastAPI
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

from app.database import engine, Base
from app.routes import router

app = FastAPI(
    title="CT-200 Document QA & Selection System",
    description="Minimal but complete backend for managing manual sections, versions, selections, and LLM QA generations.",
    version="1.0.0"
)

# Include API routes
app.include_router(router)

@app.on_event("startup")
def startup_event():
    """
    On startup:
    1. Recreate/create SQLite tables if they do not exist.
    2. Check if the placeholder PDF files exist, else automatically trigger create_sample_pdfs.py.
    """
    # Create tables
    Base.metadata.create_all(bind=engine)
    
    # Auto-generate manuals if missing
    if not os.path.exists("data/ct200_manual.pdf") or not os.path.exists("data/ct200_manual_v2.pdf"):
        print("Sample CT-200 manual PDFs not found. Auto-generating placeholders...")
        try:
            import sys
            import subprocess
            subprocess.run([sys.executable, "create_sample_pdfs.py"], check=True)
            print("Successfully auto-generated placeholder PDFs in data/")
        except Exception as e:
            print(f"Error auto-generating placeholder PDFs: {e}")

@app.get("/")
def read_root():
    return {
        "status": "healthy",
        "docs_url": "/docs",
        "message": "Welcome to the CT-200 Document QA System API."
    }
