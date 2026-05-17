from pydantic import BaseModel, EmailStr
from uuid import UUID
from datetime import datetime, date
from typing import Optional, Dict, Any

# ==========================================
# SCHEMAS DE USUÁRIO (UC01 / UC10)
# ==========================================

class UsuarioBase(BaseModel):
    email: EmailStr

class UsuarioCreate(UsuarioBase):
    senha: str

class LoginRequest(UsuarioBase):
    senha: str

class UsuarioResponse(UsuarioBase):
    id: UUID
    data_criacao: datetime
    privacy_mode_ativo: bool

    class Config:
        from_attributes = True

# ==========================================
# SCHEMAS DE BLOCOS PATRIMONIAIS (UC04 / UC08)
# ==========================================

class BlocoCreate(BaseModel):
    usuario_id: UUID
    nome: str
    tipo: str  # Deve ser validado como 'ATIVO' ou 'PASSIVO'
    categoria: str
    metadados: Optional[Dict[str, Any]] = {}
    saldo_inicial: Optional[float] = 0.0

class BlocoResponse(BlocoCreate):
    id: UUID
    data_criacao: datetime

    class Config:
        from_attributes = True

# ==========================================
# SCHEMAS DE TRANSAÇÕES (UC05 / UC06)
# ==========================================

class TransacaoCreate(BaseModel):
    bloco_id: UUID
    tipo_transacao: str  # Deve ser validado como 'RECEITA' ou 'DESPESA'
    valor: float
    data_output_ocorrencia: date = date.today()  # Fallback para a data atual
    data_ocorrencia: date
    descricao: Optional[str] = None
    origem: Optional[str] = "MANUAL"

class TransacaoResponse(TransacaoCreate):
    id: UUID
    data_registro: datetime

    class Config:
        from_attributes = True

# ==========================================
# SCHEMAS EXCLUSIVOS PARA INTEGRAÇÃO COM IA
# ==========================================

class SmartEntryRequest(BaseModel):
    usuario_id: UUID
    texto: str