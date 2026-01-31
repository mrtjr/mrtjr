# Portfolio Investment API

API REST para extração de informações do seu portfólio de investimentos, projetada para integração com GPTs customizados.

## Instalação

```bash
# Instalar dependências
pip install -r requirements.txt

# Executar a API
uvicorn api:app --host 0.0.0.0 --port 8000 --reload
```

## Documentação Interativa

Após iniciar a API, acesse:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

## Endpoints Principais

### Para GPT (Endpoint Principal)

```
GET /gpt/context
```
Retorna todo o contexto necessário para o GPT fazer análises personalizadas.

**Resposta:**
```json
{
  "success": true,
  "data": {
    "usuario": {
      "perfil_risco": "Moderado",
      "horizonte": "Médio prazo (3-5 anos)"
    },
    "portfolio": {
      "tem_portfolio": true,
      "ativos": [...],
      "analise": {
        "valor_total": "R$ 150.000,00",
        "risco": {"score": 5.2, "nivel": "Médio"},
        "retorno_esperado": "13.5%"
      }
    },
    "mercado": {
      "indices": {"IBOV": 128500, "SELIC": 11.75}
    }
  }
}
```

### Portfólio

| Endpoint | Método | Descrição |
|----------|--------|-----------|
| `/portfolio` | GET | Lista todos os ativos |
| `/portfolio/summary` | GET | Resumo analítico |
| `/portfolio/analysis` | GET | Análise completa |
| `/portfolio` | POST | Atualiza carteira completa |
| `/portfolio/asset` | POST | Adiciona um ativo |
| `/portfolio/asset/{ticker}` | DELETE | Remove um ativo |

### Mercado

| Endpoint | Método | Descrição |
|----------|--------|-----------|
| `/market/indices` | GET | Índices brasileiros |
| `/market/{ticker}` | GET | Dados de um ativo |
| `/market/quote/{ticker}` | GET | Cotação rápida |

### Pesquisa

| Endpoint | Método | Descrição |
|----------|--------|-----------|
| `/search/{ticker}` | GET | Info detalhada de ativo |
| `/search/compare?tickers=X,Y,Z` | GET | Comparar ativos |

### Simulação

| Endpoint | Método | Descrição |
|----------|--------|-----------|
| `/simulate/scenario` | POST | Simular cenário |

## Configurando GPT Actions

### 1. No ChatGPT, crie um GPT customizado

### 2. Vá em "Configure" > "Actions"

### 3. Cole o schema OpenAPI

Use o conteúdo do arquivo `openapi_gpt.json` ou acesse `http://SEU_SERVIDOR:8000/openapi.json`

### 4. Configure a autenticação

Para produção, adicione autenticação Bearer Token.

### 5. Atualize o servidor

No arquivo `openapi_gpt.json`, substitua:
```json
"servers": [
  {
    "url": "https://seu-dominio.com"
  }
]
```

## Exemplo de Uso com Python

```python
import requests

# Obter contexto para GPT
response = requests.get("http://localhost:8000/gpt/context")
context = response.json()

# Obter análise do portfólio
analysis = requests.get("http://localhost:8000/portfolio/analysis").json()

# Pesquisar ativo
petr4 = requests.get("http://localhost:8000/search/PETR4").json()

# Simular cenário
scenario = requests.post(
    "http://localhost:8000/simulate/scenario",
    json={"selic_change": 1.0, "dollar_change": 5.0}
).json()
```

## Exemplo de Uso com cURL

```bash
# Contexto para GPT
curl http://localhost:8000/gpt/context

# Resumo do portfólio
curl http://localhost:8000/portfolio/summary

# Cotação de ativo
curl http://localhost:8000/market/quote/PETR4

# Comparar ativos
curl "http://localhost:8000/search/compare?tickers=PETR4,VALE3,ITUB4"
```

## Expondo para Internet (Produção)

### Opção 1: ngrok (desenvolvimento rápido)

```bash
ngrok http 8000
```

### Opção 2: Deploy em Cloud

Recomendações:
- **Railway.app** - Deploy simples com GitHub
- **Render.com** - Free tier disponível
- **DigitalOcean App Platform**
- **AWS Lambda + API Gateway**

### Configuração com HTTPS

Para GPT Actions funcionar, você precisa de HTTPS. Use:
- Cloudflare Tunnel
- Let's Encrypt + Nginx
- Serviço de cloud com SSL automático

## Estrutura de Dados

### Ativo (Asset)
```json
{
  "ticker": "PETR4",
  "nome": "Petrobras PN",
  "classe": "Ações",
  "quantidade": 100,
  "preco_medio": 35.50
}
```

### Classes de Ativos
- Renda Fixa
- Ações
- FIIs
- Criptomoedas
- Fundos
- Outros

### Perfis de Risco
- Conservador
- Moderado
- Arrojado

## Arquitetura

```
api.py           # API FastAPI
storage.py       # Persistência em JSON
utils.py         # Cálculos financeiros
openapi_gpt.json # Schema para GPT Actions
data/
  portfolio.json   # Carteira do usuário
  user_profile.json # Perfil do investidor
```

## Licença

MIT License
