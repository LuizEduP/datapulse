from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.config import settings
from app.core.seed import seed_demo_user
from app.database import engine
from app.routers import analysis, auth, datasets


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Executado no start da API.

    Cria o usuário de demonstração (Spec 0004) para a apresentação local,
    enquanto o cadastro real (Spec 0005) não existe.
    """
    seed_demo_user()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

# Durante o desenvolvimento local, o frontend roda em http://localhost:5173.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(analysis.router)
app.include_router(datasets.router)


@app.get("/health")
def health():
    """Health check da API e da conexão com o banco."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        database = "ok"
    except Exception:
        database = "error"
    return {"status": "ok", "database": database}
