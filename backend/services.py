import hashlib
import json
import os
import requests
from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy import func
import google.generativeai as genai

from . import models, schemas

# ==========================================
# CONFIGURAÇÕES GERAIS
# ==========================================

# Configuração do Google Gemini
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# Configuração da API de Mercado (Brapi)
BRAPI_TOKEN = os.environ.get("BRAPI_TOKEN", "")

# Função auxiliar para gerar hash de senha (MVP)
def get_senha_hash(senha: str) -> str:
    return hashlib.sha256(senha.encode()).hexdigest()

# ==========================================
# BLOCO 1: GESTÃO DE BANCO DE DADOS (CRUD)
# ==========================================

def criar_usuario_db(db: Session, usuario: schemas.UsuarioCreate):
    """Cria um usuário aplicando hash na senha[cite: 4]."""
    senha_hasheada = get_senha_hash(usuario.senha)
    novo_usuario = models.Usuario(email=usuario.email, senha_hash=senha_hasheada)
    db.add(novo_usuario)
    db.commit()
    db.refresh(novo_usuario)
    return novo_usuario

def autenticar_usuario(db: Session, email: str, senha: str):
    """Verifica as credenciais do usuário."""
    usuario = db.query(models.Usuario).filter(models.Usuario.email == email).first()
    if not usuario:
        return None
    if usuario.senha_hash != get_senha_hash(senha):
        return None
    return usuario

def deletar_usuario_db(db: Session, usuario_id) -> bool:
    """Aciona o Direito ao Esquecimento, deletando o usuário em cascata[cite: 20, 22]."""
    usuario = db.query(models.Usuario).filter(models.Usuario.id == usuario_id).first()
    if not usuario:
        return False
    db.delete(usuario)
    db.commit()
    return True

def criar_bloco_db(db: Session, bloco: schemas.BlocoCreate):
    """Registra um novo bloco patrimonial flexível[cite: 7]."""
    novo_bloco = models.BlocoPatrimonial(**bloco.model_dump())
    db.add(novo_bloco)
    db.commit()
    db.refresh(novo_bloco)
    return novo_bloco

def criar_transacao_db(db: Session, transacao: schemas.TransacaoCreate):
    """Salva uma movimentação financeira vinculada a um bloco[cite: 11, 12]."""
    nova_transacao = models.Transacao(**transacao.model_dump())
    db.add(nova_transacao)
    db.commit()
    db.refresh(nova_transacao)
    return nova_transacao

def listar_blocos_com_saldo(db: Session, usuario_id):
    """Calcula o saldo atual de cada bloco iterando sobre as transações[cite: 9, 134, 135]."""
    blocos = db.query(models.BlocoPatrimonial).filter(models.BlocoPatrimonial.usuario_id == usuario_id).all()
    resultado = []
    
    for bloco in blocos:
        # Busca todas as transações deste bloco
        transacoes = db.query(models.Transacao).filter(models.Transacao.bloco_id == bloco.id).all()
        
        saldo_atual = float(bloco.saldo_inicial)
        for t in transacoes:
            if t.tipo_transacao == 'RECEITA':
                saldo_atual += float(t.valor)
            elif t.tipo_transacao == 'DESPESA':
                saldo_atual -= float(t.valor)
                
        # Serializa o bloco adicionando o saldo calculado em tempo real
        bloco_dict = {
            "id": bloco.id,
            "nome": bloco.nome,
            "tipo": bloco.tipo,
            "categoria": bloco.categoria,
            "metadados": bloco.metadados,
            "saldo_atual": saldo_atual
        }
        resultado.append(bloco_dict)
        
    return resultado

# ==========================================
# BLOCO 2: MOTOR FINANCEIRO E DASHBOARD
# ==========================================

def calcular_dashboard(db: Session, usuario_id):
    """Agrega os saldos para gerar a visão panorâmica e alocação de gráficos[cite: 10, 49]."""
    blocos_com_saldo = listar_blocos_com_saldo(db, usuario_id)
    
    total_ativos = 0.0
    total_passivos = 0.0
    distribuicao_categorias = {}
    
    for bloco in blocos_com_saldo:
        saldo = bloco["saldo_atual"]
        cat = bloco["categoria"]
        
        if bloco["tipo"] == 'ATIVO':
            total_ativos += saldo
        elif bloco["tipo"] == 'PASSIVO':
            total_passivos += saldo
            
        # Agrupa saldos por categoria para alimentar os gráficos do frontend
        if cat not in distribuicao_categorias:
            distribuicao_categorias[cat] = 0.0
        distribuicao_categorias[cat] += saldo
        
    saldo_liquido = total_ativos - total_passivos
    
    return {
        "saldo_liquido_total": saldo_liquido,
        "total_ativos": total_ativos,
        "total_passivos": total_passivos,
        "grafico_alocacao": distribuicao_categorias,
        "blocos_detalhados": blocos_com_saldo
    }

# ==========================================
# BLOCO 3: INTEGRAÇÕES COM I.A. E MERCADO
# ==========================================

def processar_smart_entry(db: Session, usuario_id, texto: str):
    """Utiliza o Gemini para extrair dados estruturados de linguagem coloquial[cite: 14, 15, 16]."""
    if not GEMINI_API_KEY:
        return None

    # Busca os blocos do usuário para a IA saber onde registrar a transação
    blocos = db.query(models.BlocoPatrimonial).filter(models.BlocoPatrimonial.usuario_id == usuario_id).all()
    if not blocos:
        return None # O usuário precisa ter pelo menos um bloco criado

    # Prepara o contexto para a IA
    lista_blocos = "\n".join([f"ID: {b.id} | Nome: {b.nome} | Tipo: {b.tipo} | Categoria: {b.categoria}" for b in blocos])
    hoje = date.today().isoformat()
    
    prompt = f"""
    Você é um assistente financeiro de extração de dados. A data de hoje é {hoje}.
    Analise o texto do usuário: "{texto}"
    
    Aqui estão os Blocos Patrimoniais disponíveis deste usuário:
    {lista_blocos}
    
    Extraia os dados da transação e escolha o bloco que melhor se encaixa com o texto.
    Retorne APENAS um JSON válido com esta estrutura exata, sem explicações ou formatação markdown:
    {{
        "bloco_id": "uuid_do_bloco_escolhido",
        "tipo_transacao": "RECEITA ou DESPESA",
        "valor": float (apenas numeros positivos),
        "data_ocorrencia": "YYYY-MM-DD",
        "descricao": "breve resumo da operacao"
    }}
    """
    
    try:
        modelo = genai.GenerativeModel('gemini-1.5-flash')
        resposta = modelo.generate_content(prompt)
        
        # Limpa possível formatação markdown do retorno da IA
        json_limpo = resposta.text.replace("```json", "").replace("```", "").strip()
        dados_ia = json.loads(json_limpo)
        
        # Salva a transação estruturada no banco marcando a origem como 'SMART_ENTRY' [cite: 52, 53, 136]
        nova_transacao = models.Transacao(
            bloco_id=dados_ia["bloco_id"],
            tipo_transacao=dados_ia["tipo_transacao"],
            valor=dados_ia["valor"],
            data_ocorrencia=dados_ia["data_ocorrencia"],
            descricao=dados_ia["descricao"],
            origem="SMART_ENTRY"
        )
        db.add(nova_transacao)
        db.commit()
        db.refresh(nova_transacao)
        
        return nova_transacao
    except Exception as e:
        print(f"Erro no Smart Entry: {e}")
        return None

def gerar_consultoria_ia(db: Session, usuario_id):
    """Envia dados anonimizados para o Gemini atuar como consultor financeiro[cite: 18, 19, 54, 55]."""
    if not GEMINI_API_KEY:
        return "Erro: Chave da API do Gemini não configurada."

    dashboard = calcular_dashboard(db, usuario_id)
    
    # Preparando dados anonimizados (sem nome, email ou ids) [cite: 18]
    dados_anonimizados = {
        "saldo_liquido": dashboard["saldo_liquido_total"],
        "ativos": dashboard["total_ativos"],
        "passivos": dashboard["total_passivos"],
        "alocacao": dashboard["grafico_alocacao"]
    }
    
    prompt = f"""
    Atue como um consultor financeiro especialista em Family Office e gestão patrimonial.
    Analise o seguinte perfil financeiro anonimizado de um cliente:
    {json.dumps(dados_anonimizados, ensure_ascii=False)}
    
    Forneça um relatório descritivo contendo:
    1. Análise geral da saúde financeira.
    2. Alertas de risco (se houver concentração de passivos).
    3. Duas recomendações acionáveis de alocação de patrimônio.
    Mantenha o tom profissional e direto.
    """
    
    try:
        modelo = genai.GenerativeModel('gemini-1.5-flash')
        resposta = modelo.generate_content(prompt)
        return resposta.text
    except Exception as e:
        return f"Erro ao gerar consultoria: {str(e)}"

def sincronizar_carteira_mercado(db: Session, usuario_id):
    """Consulta a Brapi para atualizar os saldos iniciais dos blocos que contêm Tickers[cite: 17, 30, 56]."""
    blocos = db.query(models.BlocoPatrimonial).filter(models.BlocoPatrimonial.usuario_id == usuario_id).all()
    atualizados = 0
    
    for bloco in blocos:
        # Acessamos o superpoder do JSONB: Se houver a chave 'ticker', atualizamos!
        metadados = bloco.metadados or {}
        ticker = metadados.get("ticker")
        quantidade = metadados.get("quantidade_cotas", 1)
        
        if ticker:
            try:
                # Integração com a API da Brapi [cite: 30]
                url = f"https://brapi.dev/api/quote/{ticker}"
                params = {"token": BRAPI_TOKEN} if BRAPI_TOKEN else {}
                resposta = requests.get(url, params=params)
                
                if resposta.status_code == 200:
                    dados = resposta.json()
                    preco_atual = dados["results"][0]["regularMarketPrice"]
                    
                    # Atualiza o saldo do bloco com a nova cotação de mercado [cite: 56]
                    novo_saldo = float(preco_atual) * float(quantidade)
                    bloco.saldo_inicial = novo_saldo
                    db.commit()
                    atualizados += 1
            except Exception as e:
                print(f"Erro ao sincronizar {ticker}: {e}")
                
    return {"status": f"Sincronização concluída. {atualizados} blocos atualizados."}