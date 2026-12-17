from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.schemas import (
    DashboardSummary,
    ComponentStatus,
    DashboardMetrics,
)

app = FastAPI(
    title="EcoTwin API",
    description="Urban Traffic and Carbon Dispersal Digital Twin",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "project": "EcoTwin",
        "message": "Urban Carbon Dispersal System",
        "status": "running",
    }


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "backend": "FastAPI",
        "simulation": "not_initialized",
        "rl_agent": "not_initialized",
    }


@app.get("/api/dashboard/summary", response_model=DashboardSummary)
def dashboard_summary():
    return DashboardSummary(
        project="EcoTwin",
        system_status="healthy",
        simulation=ComponentStatus(
            status="not_initialized",
            description="SUMO simulation is not initialized yet.",
        ),
        rl_agent=ComponentStatus(
            status="not_initialized",
            description="Reinforcement learning agent is not trained yet.",
        ),
        metrics=DashboardMetrics(),
    )

from .simulation_api import router as simulation_router
app.include_router(simulation_router)
