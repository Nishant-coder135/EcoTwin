from typing import Optional

from pydantic import BaseModel


class ComponentStatus(BaseModel):
    status: str
    description: str


class DashboardMetrics(BaseModel):
    active_vehicles: Optional[int] = None
    average_wait_seconds: Optional[float] = None
    co2_emissions_grams: Optional[float] = None


class DashboardSummary(BaseModel):
    project: str
    system_status: str
    simulation: ComponentStatus
    rl_agent: ComponentStatus
    metrics: DashboardMetrics
