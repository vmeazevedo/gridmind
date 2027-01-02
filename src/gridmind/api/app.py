from fastapi import FastAPI

from gridmind.api.routes import analytics, health, quality, sources

app = FastAPI(
    title="GridMind API",
    description="Open energy-sector intelligence for Brazil.",
    version="0.1.0",
)

app.include_router(health.router)
app.include_router(analytics.router)
app.include_router(quality.router)
app.include_router(sources.router)
