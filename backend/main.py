from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .physics_engine import SimulationConfig, run_simulation

ROOT = Path(__file__).resolve().parents[1]
app = FastAPI(
    title="Spacetime Lab Scientific Engine",
    version="0.3.1",
    description=(
        "A limited SI-unit magnetostatic + periodic linear-elastic support + linearized-GR diagnostic. "
        "It is not a warp-drive solver or an FTL demonstration."
    ),
)


class SimulationRequest(BaseModel):
    peak_field_t: float = Field(default=1.0, ge=1e-4, le=100.0)
    sigma_m: float = Field(default=0.25, ge=0.02, le=5.0)
    impact_ratio: float = Field(default=0.8, ge=0.05, le=2.2)
    grid_size: Literal[24, 32, 40, 48, 56, 64] = 40
    box_factor: float = Field(default=8.0, ge=6.0, le=12.0)
    support_young_modulus_pa: float = Field(default=200.0e9, ge=1.0e6, le=1.0e13)
    support_poisson_ratio: float = Field(default=0.30, gt=-0.49, lt=0.49)
    support_mass_density_kg_m3: float = Field(default=7800.0, ge=100.0, le=30000.0)


app.mount("/src", StaticFiles(directory=ROOT / "src"), name="src")


@app.get("/", response_class=FileResponse)
def index():
    return FileResponse(ROOT / "index.html")


@app.get("/styles.css", response_class=FileResponse)
def styles():
    return FileResponse(ROOT / "styles.css")


@app.get("/api/health")
def health():
    return {"status": "ok", "engine_version": "0.3.1", "scientific_scope": "magnetostatic Maxwell source + periodic linear-elastic current support + linearized GR diagnostic"}


@app.post("/api/simulate")
def simulate(payload: SimulationRequest):
    try:
        cfg = SimulationConfig(**payload.model_dump())
        return run_simulation(cfg)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:  # keep internal numerical details in server logs
        raise HTTPException(status_code=500, detail=f"Scientific solve failed: {type(exc).__name__}") from exc
