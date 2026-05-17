from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List

# Importamos nossos modelos, esquemas e a futura camada de serviços
from . import models, schemas, services
from .database import get_db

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

@router.post("/usuarios/login", tags=["Usuários"])
def login_usuario(payload: schemas.LoginRequest, db: Session = Depends(get_db)):
    """UC01: Autenticação simplificada que retorna os dados básicos para o Expo armazenar localmente."""
    usuario = services.autenticar_usuario(db, payload.email, payload.senha)
    if not usuario:
        raise HTTPException(status_code=400, detail="E-mail ou senha incorretos.")
    return {
        "usuario_id": usuario.id, 
        "email": usuario.email, 
        "privacy_mode_ativo": usuario.privacy_mode_ativo
    }

@router.delete("/usuarios/{usuario_id}", tags=["Usuários"])
def deletar_conta(usuario_id: UUID, db: Session = Depends(get_db)):
    """UC10: Exclui a conta e apaga em cascata todos os blocos e transações (Direito ao Esquecimento)."""
    sucesso = services.deletar_usuario_db(db, usuario_id)
    if not sucesso:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    return {"status": "Conta e dados excluídos com sucesso do banco local."}

# ==========================================
# BLOCOS PATRIMONIAIS (UC04 / UC08)
# ==========================================

@router.post("/blocos/", tags=["Blocos Patrimoniais"])
def criar_bloco(bloco: schemas.BlocoCreate, db: Session = Depends(get_db)):
    """UC04: Cria contêineres customizados de Ativos ou Passivos."""
    if bloco.tipo not in ['ATIVO', 'PASSIVO']:
        raise HTTPException(status_code=400, detail="Tipo inválido. Escolha 'ATIVO' ou 'PASSIVO'.")
    return services.criar_bloco_db(db, bloco)

@router.get("/blocos/{usuario_id}", tags=["Blocos Patrimoniais"])
def listar_blocos_do_usuario(usuario_id: UUID, db: Session = Depends(get_db)):
    """UC04: Retorna todos os blocos do usuário com o saldo de cada um calculado dinamicamente."""
    return services.listar_blocos_com_saldo(db, usuario_id)

@router.post("/blocos/sincronizar/{usuario_id}", tags=["Blocos Patrimoniais"])
def sincronizar_ativos_mercado(usuario_id: UUID, db: Session = Depends(get_db)):
    """UC08: Consulta APIs públicas de cotação (Brapi) para atualizar valores guardados no JSONB."""
    return services.sincronizar_carteira_mercado(db, usuario_id)

# ==========================================
# TRANSAÇÕES (UC05 e UC06)
# ==========================================

@router.post("/transacoes/manual", tags=["Transações"])
def registrar_transacao_manual(transacao: schemas.TransacaoCreate, db: Session = Depends(get_db)):
    """UC05: Registro tradicional manual via preenchimento de formulário."""
    if transacao.tipo_transacao not in ['RECEITA', 'DESPESA']:
        raise HTTPException(status_code=400, detail="Tipo inválido. Escolha 'RECEITA' ou 'DESPESA'.")
    return services.criar_transacao_db(db, transacao)

@router.post("/transacoes/smart-entry", tags=["Transações (IA)"])
def registrar_transacao_smart(payload: schemas.SmartEntryRequest, db: Session = Depends(get_db)):
    """UC06: Processa linguagem coloquial usando Inteligência Artificial e efetiva a carga de dados."""
    transacao_salva = services.processar_smart_entry(db, payload.usuario_id, payload.texto)
    if not transacao_salva:
        raise HTTPException(status_code=400, detail="A IA não conseguiu interpretar os dados ou o bloco correspondente não existe.")
    return transacao_salva

# ==========================================
# DASHBOARD E CONSULTORIA (UC03 e UC07)
# ==========================================

@router.get("/dashboard/{usuario_id}", tags=["Dashboard"])
def obter_dashboard(usuario_id: UUID, db: Session = Depends(get_db)):
    """UC03: Consolida os saldos totais e distribuições necessárias para os gráficos dinâmicos."""
    return services.calcular_dashboard(db, usuario_id)

@router.get("/consultoria/{usuario_id}", tags=["Consultoria (IA)"])
def obter_consultoria_ia(usuario_id: UUID, db: Session = Depends(get_db)):
    """UC07: Anonimiza a distribuição financeira e solicita insights personalizados ao Gemini."""
    relatorio = services.gerar_consultoria_ia(db, usuario_id)
    return {"relatorio_ia": relatorio}