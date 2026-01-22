#!/bin/bash

echo "🚀 Instalando Sistema Multi-Agente Financeiro..."
echo ""

# Verificar se Python está instalado
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 não encontrado. Instale Python 3.8+ primeiro."
    exit 1
fi

echo "✅ Python encontrado: $(python3 --version)"
echo ""

# Criar ambiente virtual
echo "📦 Criando ambiente virtual..."
python3 -m venv venv

# Ativar ambiente virtual
echo "🔌 Ativando ambiente virtual..."
source venv/bin/activate

# Instalar dependências
echo "📥 Instalando dependências..."
pip install --upgrade pip
pip install -r requirements.txt

# Criar arquivo .env se não existir
if [ ! -f .env ]; then
    echo "📝 Criando arquivo .env..."
    cp .env.example .env
    echo ""
    echo "⚠️  IMPORTANTE: Edite o arquivo .env e adicione sua ANTHROPIC_API_KEY"
    echo ""
fi

# Criar diretório de dados
echo "📁 Criando diretório de dados..."
mkdir -p data

echo ""
echo "✅ Instalação concluída!"
echo ""
echo "📋 Próximos passos:"
echo "1. Edite o arquivo .env e adicione sua ANTHROPIC_API_KEY"
echo "2. Obtenha sua chave em: https://console.anthropic.com/"
echo "3. Execute o sistema com: streamlit run app.py"
echo ""
echo "🎉 Pronto para usar!"
