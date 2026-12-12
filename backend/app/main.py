import sys
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text

# Ensure repository root is on sys.path even if uvicorn is launched from backend/
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.database import engine, Base, SessionLocal, get_db
from backend.app.models.drug import Drug
from backend.app.models.calculation_log import CalculationLog
from backend.app.api.drugs import router as drugs_router
from backend.app.api.calculate import router as calculate_router


DEFAULT_DRUGS = [
    {
        "name": "Vankomisin",
        "active_ingredient": "Vancomycin Hydrochloride",
        "standard_dose_mg": 1000.0,
        "therapeutic_range_min": 10.0,
        "therapeutic_range_max": 20.0,
        "renal_clearance_flag": True,
    },
    {
        "name": "Digoksin",
        "active_ingredient": "Digoxin",
        "standard_dose_mg": 0.25,
        "therapeutic_range_min": 0.8,
        "therapeutic_range_max": 2.0,
        "renal_clearance_flag": True,
    },
    {
        "name": "Lityum",
        "active_ingredient": "Lithium Carbonate",
        "standard_dose_mg": 300.0,
        "therapeutic_range_min": 0.6,
        "therapeutic_range_max": 1.2,
        "renal_clearance_flag": True,
    },
    {
        "name": "Gentamisin",
        "active_ingredient": "Gentamicin Sulfate",
        "standard_dose_mg": 80.0,
        "therapeutic_range_min": 5.0,
        "therapeutic_range_max": 10.0,
        "renal_clearance_flag": True,
    },
]


def ensure_default_drugs_seeded(db: Session) -> int:
    """Inserts any missing default NTI medications and returns the count added."""
    existing_drugs = db.query(Drug).all()
    existing_names = {d.name.strip().lower() for d in existing_drugs}
    existing_ingredients = {d.active_ingredient.strip().lower() for d in existing_drugs}

    to_add = [
        Drug(**spec)
        for spec in DEFAULT_DRUGS
        if spec["name"].strip().lower() not in existing_names
        and spec["active_ingredient"].strip().lower() not in existing_ingredients
    ]
    if to_add:
        db.add_all(to_add)
        db.commit()
    return len(to_add)


def seed_default_drugs_if_empty():
    """Seeds default NTI medications on startup, including newly added defaults."""
    db = SessionLocal()
    try:
        added_count = ensure_default_drugs_seeded(db)
        if added_count > 0:
            print(f"[Database] Seeded {added_count} default NTI drug(s) successfully.")
    except Exception as exc:
        print(f"[Database Warning] Auto-seeding drugs skipped: {exc}")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables automatically on startup
    try:
        Base.metadata.create_all(bind=engine)
        seed_default_drugs_if_empty()
    except Exception as e:
        print(f"[Lifespan Warning] Could not initialize database on startup: {e}")
    yield


app = FastAPI(
    title="Personalised Drug Dosage Calculation API",
    description="Backend calculation engine for Narrow Therapeutic Index (NTI) drug dosage and renal clearance (Cockcroft-Gault).",
    version="1.0.0",
    lifespan=lifespan
)

# CORS setup for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers
app.include_router(drugs_router)
app.include_router(calculate_router)


@app.get("/")
def root():
    return {
        "project": "Personalised Drug Dosage Calculation App",
        "version": "1.0.0",
        "status": "online",
        "docs_url": "/docs"
    }


@app.get("/health/db")
def check_db_health(db: Session = Depends(get_db)):
    """Verifies active connectivity to the configured database."""
    try:
        db.execute(text("SELECT 1"))
        return {
            "status": "healthy",
            "database": "connected"
        }
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database connection error: {str(exc)}"
        )


@app.post("/api/seed-drugs", status_code=status.HTTP_201_CREATED)
def seed_initial_drugs(db: Session = Depends(get_db)):
    """Seeds default Narrow Therapeutic Index (NTI) drugs for clinical testing."""
    added_count = ensure_default_drugs_seeded(db)
    total_count = db.query(Drug).count()
    if added_count == 0:
        return {
            "message": "Database already contains all default drug records.",
            "count": total_count
        }
    return {
        "message": "Default NTI drugs seeded successfully.",
        "added": added_count,
        "count": total_count
    }
