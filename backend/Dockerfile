# Usamos uma imagem oficial do Python, leve (slim)
FROM python:3.11-slim

# Evita que o Python crie arquivos .pyc e força o log a aparecer no terminal na hora
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# Define a pasta de trabalho dentro do contêiner
WORKDIR /app

# Instala as dependências do sistema necessárias para o PostgreSQL (psycopg2)
RUN apt-get update \
    && apt-get install -y libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

# Copia o arquivo de bibliotecas e instala
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia todo o resto do código da pasta backend para o contêiner
COPY . .