from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from src.config.settings import settings
from src.api.routes import router
from src.database.session import engine, Base
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

# Create tables if they don't exist (useful for dev, but schema.sql handles this generally)
# Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Vigilante Storage API",
    description="Storage, indexation and serving of images for the Vigilante Ecosystem.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

if __name__ == "__main__":
    logger.info(f"Starting Vigilante_Storage on {settings.app_host}:{settings.app_port}")
    uvicorn.run(
        "src.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=True
    )
