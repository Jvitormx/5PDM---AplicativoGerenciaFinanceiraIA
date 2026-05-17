from pydantic import BaseModel, EmailStr
from uuid import UUID
from datetime import datetime

# Base para o usuário (campos comuns)
class UsuarioBase(BaseModel):
    email: EmailStr

# Esquema para CRIAR o usuário (requer senha)
class UsuarioCreate(UsuarioBase):
    senha: str

# Esquema para RESPONDER ao aplicativo (esconde a senha, mostra o ID gerado)
class UsuarioResponse(UsuarioBase):
    id: UUID
    data_criacao: datetime
    privacy_mode_ativo: bool

    class Config:
        # Essencial: diz ao Pydantic para ler os objetos do SQLAlchemy sem reclamar
        from_attributes = True