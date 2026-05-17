from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from . import models, schemas
from .database import engine, get_db

# A Mágica acontece aqui: Cria todas as tabelas no banco de dados se não existirem
models.Base.metadata.create_all(bind=engine)

# Inicia a API com um título bonito para o Swagger
app = FastAPI(
    title="API - Family Office & Finanças",
    description="Backend do MVP de gestão patrimonial com IA",
    version="1.0.0"
)

# 1. Rota de Teste (Health Check)
@app.get("/")
def read_root():
    return {"status": "A API está viva, conectada e rodando perfeitamente!"}

# 2. Rota de Teste de Banco: Criar um Usuário
@app.post("/usuarios/", response_model=schemas.UsuarioResponse)
def criar_usuario(usuario: schemas.UsuarioCreate, db: Session = Depends(get_db)):
    
    # Verifica se o email já existe para não quebrar o banco
    db_user = db.query(models.Usuario).filter(models.Usuario.email == usuario.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email já cadastrado.")
    
    # Cria o usuário no banco (Nota: Em um app real, faríamos o hash da senha aqui)
    novo_usuario = models.Usuario(email=usuario.email, senha_hash=usuario.senha)
    db.add(novo_usuario)
    db.commit()
    db.refresh(novo_usuario) # Atualiza o objeto com o ID gerado pelo PostgreSQL
    
    return novo_usuario