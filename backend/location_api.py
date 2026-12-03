"""Run with: uvicorn backend.location_api:app --host 0.0.0.0 --port 8000
Protect this endpoint with authentication before exposing it to the internet.
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from backend.private_tracker import save_position, get_positions
app = FastAPI(title="RouteWise Vehicle GPS API")
class Position(BaseModel):
    vehicle_id: str = Field(min_length=1, max_length=80)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracy: float | None = None
    speed: float | None = None
    heading: float | None = None
    updated_at: str | None = None
@app.get("/health")
def health(): return {"status":"ok"}
@app.post("/api/vehicle-position")
def update_position(p: Position):
    try: return save_position(**p.model_dump())
    except ValueError as e: raise HTTPException(status_code=400, detail=str(e))
@app.get("/api/vehicles")
def vehicles(): return get_positions()
