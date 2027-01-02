from fastapi import APIRouter

router = APIRouter(tags=["Health"])


@router.get("/")
def root():
    return {
        "service": "gridmind-api",
        "status": "ok",
        "health": "/health",
        "docs": "/docs",
        "openapi": "/openapi.json",
    }


@router.get("/health")
def health():
    return {
        "status": "ok",
        "service": "gridmind-api",
    }
