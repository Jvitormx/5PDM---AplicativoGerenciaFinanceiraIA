from sqlalchemy import Column, String, Boolean, Numeric, Date, DateTime, ForeignKey, Enum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from .database import Base

class Usuario(Base):
    __tablename__ = "usuarios"

    # Usa UUID nativo do PostgreSQL gerado pelo Python
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    senha_hash = Column(String(255), nullable=False)
    data_criacao = Column(DateTime(timezone=True), server_default=func.now())
    privacy_mode_ativo = Column(Boolean, default=False)

    # Relacionamento: Se apagar o usuário, apaga os blocos (cascade)
    blocos = relationship("BlocoPatrimonial", back_populates="usuario", cascade="all, delete-orphan")

class BlocoPatrimonial(Base):
    __tablename__ = "blocos_patrimoniais"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    usuario_id = Column(UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    
    nome = Column(String(100), nullable=False)
    tipo = Column(String(20), nullable=False) # 'ATIVO' ou 'PASSIVO'
    categoria = Column(String(50), nullable=False)
    
    # O Superpoder da Flexibilidade! Aceita qualquer dicionário Python.
    metadados = Column(JSONB, default=dict) 
    
    saldo_inicial = Column(Numeric(15, 2), default=0.00)
    data_criacao = Column(DateTime(timezone=True), server_default=func.now())

    # Relacionamentos
    usuario = relationship("Usuario", back_populates="blocos")
    transacoes = relationship("Transacao", back_populates="bloco", cascade="all, delete-orphan")

class Transacao(Base):
    __tablename__ = "transacoes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    bloco_id = Column(UUID(as_uuid=True), ForeignKey("blocos_patrimoniais.id", ondelete="CASCADE"), nullable=False)
    
    tipo_transacao = Column(String(20), nullable=False) # 'RECEITA' ou 'DESPESA'
    valor = Column(Numeric(15, 2), nullable=False)
    data_ocorrencia = Column(Date, nullable=False)
    descricao = Column(String(255), nullable=True)
    
    # Origem ajuda a saber se foi o usuário que digitou ou se a IA fez sozinha
    origem = Column(String(50), default="MANUAL") 
    data_registro = Column(DateTime(timezone=True), server_default=func.now())

    # Relacionamento
    bloco = relationship("BlocoPatrimonial", back_populates="transacoes")