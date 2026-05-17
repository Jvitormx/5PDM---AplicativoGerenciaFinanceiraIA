from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List

# Importamos nossos modelos, esquemas e a conexão do banco
from . import models, schemas, services
from .database import get_db

# Inicializamos o roteador (que depois será acoplado ao main.py)
router = APIRouter()

# ==========================================
# USUÁRIOS (UC01 / UC10)
# ==========================================

@router.post("/usuarios/", response_model=schemas.UsuarioResponse, tags=["Usuários"])
def criar_usuario(usuario: schemas.UsuarioCreate, db: Session = Depends(get_db)):
    """Cria um novo usuário no sistema."""
    db_user = db.query(models.Usuario).filter(models.Usuario.email == usuario.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email já cadastrado.")
    
    return services.criar_usuario_db(db, usuario)

@router.delete("/usuarios/{usuario_id}", tags=["Usuários"])
def deletar_conta(usuario_id: UUID, db: Session = Depends(get_db)):
    """UC10: Exclui a conta e apaga em cascata todos os blocos e transações."""
    sucesso = services.deletar_usuario_db(db, usuario_id)
    if not sucesso:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    return {"status": "Conta e dados excluídos com sucesso (Direito ao Esquecimento)."}

# ==========================================
# BLOCOS PATRIMONIAIS (UC04)
# ==========================================

@router.post("/blocos/", tags=["Blocos Patrimoniais"])
def criar_bloco(bloco: schemas.BlocoCreate, db: Session = Depends(get_db)):
    """UC04: Permite ao Usuário criar categorias de Ativos e Passivos."""
    return services.criar_bloco_db(db, bloco)

@router.get("/blocos/{usuario_id}", tags=["Blocos Patrimoniais"])
def listar_blocos_do_usuario(usuario_id: UUID, db: Session = Depends(get_db)):
    """UC04: Lista todos os blocos de um usuário."""
    return db.query(models.BlocoPatrimonial).filter(models.BlocoPatrimonial.usuario_id == usuario_id).all()

# ==========================================
# TRANSAÇÕES (UC05 e UC06)
# ==========================================

@router.post("/transacoes/manual", tags=["Transações"])
def registrar_transacao_manual(transacao: schemas.TransacaoCreate, db: Session = Depends(get_db)):
    """UC05: Registra uma despesa ou receita de forma tradicional (formulário)."""
    return services.criar_transacao_db(db, transacao)

@router.post("/transacoes/smart-entry", tags=["Transações (IA)"])
def registrar_transacao_smart(payload: schemas.SmartEntryRequest, db: Session = Depends(get_db)):
    """UC06: O usuário insere texto livre e o Gemini estrutura a transação."""
    # Aqui o router apenas recebe o texto e delega a IA para o services.py
    transacao_salva = services.processar_smart_entry(db, payload.usuario_id, payload.texto)
    if not transacao_salva:
        raise HTTPException(status_code=400, detail="A IA não conseguiu interpretar a transação.")
    return transacao_salva

# ==========================================
# DASHBOARD E CONSULTORIA (UC03 e UC07)
# ==========================================

@router.get("/dashboard/{usuario_id}", tags=["Dashboard"])
def obter_dashboard(usuario_id: UUID, db: Session = Depends(get_db)):
    """UC03: Calcula e exibe o saldo líquido e alocação."""
    return services.calcular_dashboard(db, usuario_id)

@router.get("/consultoria/{usuario_id}", tags=["Consultoria (IA)"])
def obter_consultoria_ia(usuario_id: UUID, db: Session = Depends(get_db)):
    """UC07: Anonimiza saldos e envia para a IA gerar recomendações financeiras."""
    relatorio = services.gerar_consultoria_ia(db, usuario_id)
    return {"relatorio_ia": relatorio}