from fastapi import FastAPI
from . import models, routers
from .database import engine

# Cria as tabelas no PostgreSQL se não existirem
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="API - Gestão Patrimonial Modular",
    description="Backend do MVP com PostgreSQL e IA Generativa",
    version="1.0.0"
)

# Conecta todas as rotas que criamos no arquivo routers.py
app.include_router(routers.router)

@app.get("/", tags=["Health Check"])
def read_root():
    return {"status": "A API está viva e operante!"}