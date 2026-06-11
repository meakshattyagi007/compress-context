from fastapi import APIRouter
from app.api.v1.endpoints import compress

api_router = APIRouter()
api_router.include_router(compress.router, prefix="", tags=["Compression"])
