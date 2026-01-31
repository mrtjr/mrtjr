"""
API REST para Extração de Portfólio de Investimentos
=====================================================
Esta API permite que um GPT customizado acesse informações
do seu portfólio de investimentos e dados de mercado.

Executar: uvicorn api:app --host 0.0.0.0 --port 8000 --reload
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta
import yfinance as yf
import json
import os
import requests

# Importar funções existentes do projeto
from storage import StorageManager
from utils import (
    calculate_portfolio_value,
    calculate_asset_allocation,
    calculate_risk_score,
    calculate_expected_return,
    calculate_diversification_score,
    compare_with_benchmarks,
    generate_portfolio_summary,
    get_current_price,
    get_market_data,
    get_brazilian_indices,
    get_risk_level_info,
    format_currency,
    format_percentage
)

# ==================== CONFIGURAÇÃO ====================

app = FastAPI(
    title="Portfolio Investment API",
    description="""
    API para extração de informações de portfólio de investimentos.

    ## Funcionalidades

    * **Portfólio**: Gerenciar e consultar sua carteira de investimentos
    * **Mercado**: Obter cotações e dados de mercado em tempo real
    * **Análise**: Receber análises completas do seu portfólio
    * **Pesquisa**: Buscar informações sobre ativos específicos

    ## Uso com GPT

    Esta API foi projetada para ser consumida por GPTs customizados,
    fornecendo contexto financeiro personalizado para análises.
    """,
    version="1.0.0",
    contact={
        "name": "Portfolio API",
    },
)

# CORS - permitir acesso de qualquer origem (necessário para GPT Actions)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Inicializar storage
storage = StorageManager()


# ==================== MODELOS PYDANTIC ====================

class Asset(BaseModel):
    """Modelo de um ativo na carteira"""
    ticker: str = Field(..., description="Código do ativo (ex: PETR4, ITUB4)")
    nome: str = Field(..., description="Nome do ativo")
    classe: str = Field(..., description="Classe do ativo: Renda Fixa, Ações, FIIs, Criptomoedas, Fundos, Outros")
    quantidade: float = Field(..., gt=0, description="Quantidade de cotas/ações")
    preco_medio: float = Field(..., gt=0, description="Preço médio de compra")


class PortfolioUpdate(BaseModel):
    """Modelo para atualização do portfólio"""
    assets: List[Asset] = Field(..., description="Lista de ativos da carteira")


class AssetSearch(BaseModel):
    """Modelo para pesquisa de ativo"""
    ticker: str = Field(..., description="Código do ativo para pesquisar")
    include_history: bool = Field(default=True, description="Incluir histórico de preços")
    period: str = Field(default="1mo", description="Período do histórico: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max")


class ScenarioSimulation(BaseModel):
    """Modelo para simulação de cenário"""
    selic_change: Optional[float] = Field(default=0, description="Variação da Selic em pontos percentuais")
    dollar_change: Optional[float] = Field(default=0, description="Variação do dólar em %")
    ipca_change: Optional[float] = Field(default=0, description="Variação do IPCA em pontos percentuais")


# ==================== ENDPOINTS - PORTFÓLIO ====================

@app.get("/", tags=["Info"])
async def root():
    """Informações da API"""
    return {
        "name": "Portfolio Investment API",
        "version": "1.0.0",
        "description": "API para extração de portfólio de investimentos para GPT",
        "endpoints": {
            "portfolio": "/portfolio",
            "portfolio_summary": "/portfolio/summary",
            "portfolio_analysis": "/portfolio/analysis",
            "market_data": "/market/{ticker}",
            "indices": "/market/indices",
            "search": "/search/{ticker}",
        }
    }


@app.get("/portfolio", tags=["Portfólio"])
async def get_portfolio():
    """
    Retorna a carteira de investimentos completa.

    Retorna todos os ativos cadastrados com ticker, nome, classe,
    quantidade e preço médio.
    """
    portfolio = storage.load_portfolio()
    return {
        "success": True,
        "data": portfolio,
        "count": len(portfolio),
        "timestamp": datetime.now().isoformat()
    }


@app.get("/portfolio/summary", tags=["Portfólio"])
async def get_portfolio_summary():
    """
    Retorna um resumo analítico do portfólio.

    Inclui:
    - Valor total da carteira
    - Alocação por classe de ativo
    - Score de risco (0-10)
    - Score de diversificação (0-10)
    - Retorno esperado anual
    - Comparação com benchmarks
    """
    portfolio = storage.load_portfolio()

    if not portfolio:
        return {
            "success": True,
            "message": "Portfólio vazio",
            "data": None
        }

    summary = generate_portfolio_summary(portfolio)
    expected_return = summary["retorno_esperado"]
    benchmarks = compare_with_benchmarks(expected_return)

    return {
        "success": True,
        "data": {
            "valor_total": summary["valor_total"],
            "valor_total_formatado": format_currency(summary["valor_total"]),
            "num_ativos": summary["num_ativos"],
            "alocacao_por_classe": summary["alocacao"],
            "score_risco": summary["score_risco"],
            "nivel_risco": summary["nivel_risco"]["nivel"],
            "descricao_risco": summary["nivel_risco"]["descricao"],
            "score_diversificacao": summary["score_diversificacao"],
            "retorno_esperado_anual": f"{expected_return}%",
            "comparacao_benchmarks": benchmarks
        },
        "timestamp": datetime.now().isoformat()
    }


@app.get("/portfolio/analysis", tags=["Portfólio"])
async def get_portfolio_analysis():
    """
    Retorna análise completa do portfólio para consumo do GPT.

    Esta é a principal endpoint para o GPT obter contexto completo
    sobre o portfólio do usuário, incluindo:
    - Lista detalhada de ativos com valores atuais
    - Métricas de risco e diversificação
    - Comparação com benchmarks
    - Recomendações baseadas no perfil
    """
    portfolio = storage.load_portfolio()
    user_profile = storage.load_user_profile()

    if not portfolio:
        return {
            "success": True,
            "message": "Portfólio vazio - usuário não cadastrou ativos ainda",
            "data": None,
            "user_profile": user_profile
        }

    # Calcular métricas
    summary = generate_portfolio_summary(portfolio)
    expected_return = summary["retorno_esperado"]
    benchmarks = compare_with_benchmarks(expected_return)

    # Enriquecer dados dos ativos com preços atuais
    enriched_assets = []
    for asset in portfolio:
        ticker = asset.get('ticker', '')
        current_price = None
        variation = None

        # Tentar obter preço atual (com sufixo .SA para ações brasileiras)
        if ticker and not ticker.startswith("TESOURO") and not ticker.startswith("CDB"):
            ticker_yahoo = f"{ticker}.SA" if not ticker.endswith('.SA') else ticker
            try:
                current_price = get_current_price(ticker_yahoo)
                if current_price and asset.get('preco_medio'):
                    variation = ((current_price - asset['preco_medio']) / asset['preco_medio']) * 100
            except:
                pass

        enriched_asset = {
            **asset,
            "valor_investido": asset['quantidade'] * asset['preco_medio'],
            "preco_atual": current_price,
            "variacao_percentual": round(variation, 2) if variation else None,
            "valor_atual": asset['quantidade'] * current_price if current_price else None
        }
        enriched_assets.append(enriched_asset)

    # Calcular valor atual total
    valor_atual_total = sum(
        a['valor_atual'] for a in enriched_assets if a['valor_atual']
    )
    valor_investido_total = summary["valor_total"]

    # Montar resposta completa para o GPT
    analysis = {
        "resumo_executivo": {
            "valor_investido_total": valor_investido_total,
            "valor_investido_formatado": format_currency(valor_investido_total),
            "valor_atual_estimado": valor_atual_total if valor_atual_total > 0 else None,
            "num_ativos": len(portfolio),
            "num_classes": len(summary["alocacao"]),
        },
        "metricas_risco": {
            "score_risco": summary["score_risco"],
            "nivel": summary["nivel_risco"]["nivel"],
            "descricao": summary["nivel_risco"]["descricao"],
            "score_diversificacao": summary["score_diversificacao"]
        },
        "alocacao": {
            "por_classe": summary["alocacao"],
            "recomendacao_perfil": _get_allocation_recommendation(
                summary["alocacao"],
                user_profile.get("perfil_risco", "Moderado")
            )
        },
        "performance": {
            "retorno_esperado_anual": expected_return,
            "comparacao_cdi": benchmarks["CDI"],
            "comparacao_ibovespa": benchmarks["IBOVESPA"],
            "comparacao_ifix": benchmarks["IFIX"],
            "comparacao_poupanca": benchmarks["Poupança"]
        },
        "ativos_detalhados": enriched_assets,
        "perfil_usuario": user_profile
    }

    return {
        "success": True,
        "data": analysis,
        "timestamp": datetime.now().isoformat(),
        "nota": "Use estes dados para fornecer análises personalizadas ao usuário"
    }


@app.post("/portfolio", tags=["Portfólio"])
async def update_portfolio(portfolio_update: PortfolioUpdate):
    """
    Atualiza a carteira de investimentos completa.

    Substitui todos os ativos existentes pelos novos informados.
    """
    assets_dict = [asset.dict() for asset in portfolio_update.assets]
    storage.save_portfolio(assets_dict)

    return {
        "success": True,
        "message": f"Portfólio atualizado com {len(assets_dict)} ativos",
        "data": assets_dict
    }


@app.post("/portfolio/asset", tags=["Portfólio"])
async def add_asset(asset: Asset):
    """
    Adiciona um novo ativo à carteira.

    Se o ativo já existir (mesmo ticker), atualiza os dados.
    """
    portfolio = storage.load_portfolio()
    asset_dict = asset.dict()

    # Verificar se ativo já existe
    existing_idx = None
    for idx, existing in enumerate(portfolio):
        if existing.get('ticker') == asset_dict['ticker']:
            existing_idx = idx
            break

    if existing_idx is not None:
        portfolio[existing_idx] = asset_dict
        message = f"Ativo {asset_dict['ticker']} atualizado"
    else:
        portfolio.append(asset_dict)
        message = f"Ativo {asset_dict['ticker']} adicionado"

    storage.save_portfolio(portfolio)

    return {
        "success": True,
        "message": message,
        "data": asset_dict
    }


@app.delete("/portfolio/asset/{ticker}", tags=["Portfólio"])
async def remove_asset(ticker: str):
    """
    Remove um ativo da carteira pelo ticker.
    """
    portfolio = storage.load_portfolio()
    original_count = len(portfolio)

    portfolio = [a for a in portfolio if a.get('ticker') != ticker]

    if len(portfolio) == original_count:
        raise HTTPException(status_code=404, detail=f"Ativo {ticker} não encontrado")

    storage.save_portfolio(portfolio)

    return {
        "success": True,
        "message": f"Ativo {ticker} removido da carteira"
    }


# ==================== ENDPOINTS - MERCADO ====================

@app.get("/market/indices", tags=["Mercado"])
async def get_indices():
    """
    Retorna cotações dos principais índices brasileiros.

    Inclui: IBOVESPA, IFIX, e taxa SELIC estimada.
    """
    indices = get_brazilian_indices()

    return {
        "success": True,
        "data": indices,
        "timestamp": datetime.now().isoformat()
    }


@app.get("/market/{ticker}", tags=["Mercado"])
async def get_asset_market_data(
    ticker: str,
    period: str = Query(default="1mo", description="Período: 1d, 5d, 1mo, 3mo, 6mo, 1y")
):
    """
    Retorna dados de mercado de um ativo específico.

    Inclui preço atual, variação, e histórico de preços.
    """
    # Adicionar sufixo .SA para ações brasileiras se necessário
    ticker_yahoo = f"{ticker}.SA" if not ticker.endswith('.SA') and not ticker.startswith('^') else ticker

    try:
        asset = yf.Ticker(ticker_yahoo)
        info = asset.info
        history = asset.history(period=period)

        if history.empty:
            raise HTTPException(status_code=404, detail=f"Ativo {ticker} não encontrado")

        current_price = float(history['Close'].iloc[-1])
        open_price = float(history['Open'].iloc[0])
        variation = ((current_price - open_price) / open_price) * 100

        # Preparar histórico
        history_data = []
        for date, row in history.iterrows():
            history_data.append({
                "date": date.strftime("%Y-%m-%d"),
                "open": round(float(row['Open']), 2),
                "high": round(float(row['High']), 2),
                "low": round(float(row['Low']), 2),
                "close": round(float(row['Close']), 2),
                "volume": int(row['Volume'])
            })

        return {
            "success": True,
            "data": {
                "ticker": ticker,
                "name": info.get('longName') or info.get('shortName', ticker),
                "sector": info.get('sector'),
                "industry": info.get('industry'),
                "current_price": current_price,
                "currency": info.get('currency', 'BRL'),
                "variation_period": round(variation, 2),
                "market_cap": info.get('marketCap'),
                "pe_ratio": info.get('trailingPE'),
                "dividend_yield": info.get('dividendYield'),
                "52_week_high": info.get('fiftyTwoWeekHigh'),
                "52_week_low": info.get('fiftyTwoWeekLow'),
                "history": history_data[-30:]  # Últimos 30 registros
            },
            "period": period,
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao obter dados: {str(e)}")


@app.get("/market/quote/{ticker}", tags=["Mercado"])
async def get_quick_quote(ticker: str):
    """
    Retorna cotação rápida de um ativo (apenas preço atual).
    """
    ticker_yahoo = f"{ticker}.SA" if not ticker.endswith('.SA') and not ticker.startswith('^') else ticker

    price = get_current_price(ticker_yahoo)

    if price is None:
        raise HTTPException(status_code=404, detail=f"Não foi possível obter cotação de {ticker}")

    return {
        "success": True,
        "data": {
            "ticker": ticker,
            "price": price,
            "formatted": format_currency(price)
        },
        "timestamp": datetime.now().isoformat()
    }


# ==================== ENDPOINTS - PESQUISA ====================

@app.get("/search/{ticker}", tags=["Pesquisa"])
async def search_asset_info(
    ticker: str,
    include_fundamentals: bool = Query(default=True, description="Incluir dados fundamentalistas"),
    include_news: bool = Query(default=False, description="Incluir notícias recentes")
):
    """
    Pesquisa informações detalhadas sobre um ativo.

    Retorna dados fundamentalistas, métricas financeiras e
    informações da empresa para análise.
    """
    ticker_yahoo = f"{ticker}.SA" if not ticker.endswith('.SA') and not ticker.startswith('^') else ticker

    try:
        asset = yf.Ticker(ticker_yahoo)
        info = asset.info

        if not info or 'regularMarketPrice' not in info and 'currentPrice' not in info:
            # Tentar sem sufixo
            asset = yf.Ticker(ticker)
            info = asset.info

        result = {
            "ticker": ticker,
            "nome": info.get('longName') or info.get('shortName', ticker),
            "tipo": info.get('quoteType'),
            "setor": info.get('sector'),
            "industria": info.get('industry'),
            "descricao": info.get('longBusinessSummary'),
            "website": info.get('website'),
            "pais": info.get('country'),
            "moeda": info.get('currency', 'BRL'),
            "preco_atual": info.get('regularMarketPrice') or info.get('currentPrice'),
        }

        if include_fundamentals:
            result["fundamentals"] = {
                "market_cap": info.get('marketCap'),
                "enterprise_value": info.get('enterpriseValue'),
                "pe_ratio": info.get('trailingPE'),
                "forward_pe": info.get('forwardPE'),
                "peg_ratio": info.get('pegRatio'),
                "price_to_book": info.get('priceToBook'),
                "price_to_sales": info.get('priceToSalesTrailing12Months'),
                "ev_to_revenue": info.get('enterpriseToRevenue'),
                "ev_to_ebitda": info.get('enterpriseToEbitda'),
                "profit_margins": info.get('profitMargins'),
                "operating_margins": info.get('operatingMargins'),
                "return_on_equity": info.get('returnOnEquity'),
                "return_on_assets": info.get('returnOnAssets'),
                "revenue_growth": info.get('revenueGrowth'),
                "earnings_growth": info.get('earningsGrowth'),
                "dividend_yield": info.get('dividendYield'),
                "dividend_rate": info.get('dividendRate'),
                "payout_ratio": info.get('payoutRatio'),
                "beta": info.get('beta'),
                "52_week_high": info.get('fiftyTwoWeekHigh'),
                "52_week_low": info.get('fiftyTwoWeekLow'),
                "50_day_average": info.get('fiftyDayAverage'),
                "200_day_average": info.get('twoHundredDayAverage'),
            }

            # Remover valores None
            result["fundamentals"] = {k: v for k, v in result["fundamentals"].items() if v is not None}

        return {
            "success": True,
            "data": result,
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro na pesquisa: {str(e)}")


@app.get("/search/compare", tags=["Pesquisa"])
async def compare_assets(
    tickers: str = Query(..., description="Tickers separados por vírgula (ex: PETR4,VALE3,ITUB4)")
):
    """
    Compara múltiplos ativos lado a lado.

    Útil para análise comparativa de investimentos.
    """
    ticker_list = [t.strip().upper() for t in tickers.split(",")]

    if len(ticker_list) > 10:
        raise HTTPException(status_code=400, detail="Máximo de 10 ativos por comparação")

    results = []
    for ticker in ticker_list:
        ticker_yahoo = f"{ticker}.SA" if not ticker.endswith('.SA') else ticker

        try:
            asset = yf.Ticker(ticker_yahoo)
            info = asset.info
            history = asset.history(period="1y")

            if not history.empty:
                current = float(history['Close'].iloc[-1])
                year_ago = float(history['Close'].iloc[0])
                ytd_return = ((current - year_ago) / year_ago) * 100
            else:
                current = None
                ytd_return = None

            results.append({
                "ticker": ticker,
                "nome": info.get('longName') or info.get('shortName', ticker),
                "setor": info.get('sector'),
                "preco_atual": current,
                "retorno_12m": round(ytd_return, 2) if ytd_return else None,
                "pe_ratio": info.get('trailingPE'),
                "dividend_yield": info.get('dividendYield'),
                "market_cap": info.get('marketCap'),
                "beta": info.get('beta')
            })
        except:
            results.append({
                "ticker": ticker,
                "error": "Não foi possível obter dados"
            })

    return {
        "success": True,
        "data": results,
        "count": len(results),
        "timestamp": datetime.now().isoformat()
    }


# ==================== ENDPOINTS - SIMULAÇÃO ====================

@app.post("/simulate/scenario", tags=["Simulação"])
async def simulate_scenario(scenario: ScenarioSimulation):
    """
    Simula impacto de cenários macroeconômicos no portfólio.

    Permite simular variações de Selic, Dólar e IPCA.
    """
    portfolio = storage.load_portfolio()

    if not portfolio:
        return {
            "success": False,
            "message": "Portfólio vazio - não é possível simular"
        }

    # Impactos estimados por classe de ativo
    impacts = {
        "Renda Fixa": {
            "selic": 0.5,   # Positivamente correlacionado
            "dollar": 0.1,  # Baixa correlação
            "ipca": 0.3     # Moderadamente correlacionado
        },
        "Ações": {
            "selic": -0.8,  # Negativamente correlacionado
            "dollar": 0.3,  # Exportadoras se beneficiam
            "ipca": -0.5    # Negativo para consumo
        },
        "FIIs": {
            "selic": -0.6,  # Negativamente correlacionado
            "dollar": 0.1,  # Baixa correlação
            "ipca": 0.4     # Contratos indexados
        },
        "Criptomoedas": {
            "selic": -0.3,  # Baixa correlação
            "dollar": 0.8,  # Alta correlação
            "ipca": 0.2     # Proteção inflação
        },
        "Fundos": {
            "selic": -0.2,
            "dollar": 0.2,
            "ipca": 0.1
        },
        "Outros": {
            "selic": 0,
            "dollar": 0,
            "ipca": 0
        }
    }

    # Calcular impacto
    total_impact = 0
    impacts_by_class = {}

    allocation = calculate_asset_allocation(portfolio)
    total_value = calculate_portfolio_value(portfolio)

    for asset_class, percentage in allocation.items():
        class_impacts = impacts.get(asset_class, impacts["Outros"])

        impact = (
            scenario.selic_change * class_impacts["selic"] +
            scenario.dollar_change * class_impacts["dollar"] / 100 +
            scenario.ipca_change * class_impacts["ipca"]
        )

        class_value = total_value * (percentage / 100)
        class_impact_value = class_value * (impact / 100)

        impacts_by_class[asset_class] = {
            "percentual_impacto": round(impact, 2),
            "valor_impacto": round(class_impact_value, 2)
        }

        total_impact += (percentage / 100) * impact

    new_value = total_value * (1 + total_impact / 100)

    return {
        "success": True,
        "data": {
            "cenario": {
                "variacao_selic": f"{scenario.selic_change:+.2f}pp",
                "variacao_dolar": f"{scenario.dollar_change:+.2f}%",
                "variacao_ipca": f"{scenario.ipca_change:+.2f}pp"
            },
            "valor_atual": total_value,
            "valor_projetado": round(new_value, 2),
            "impacto_total_percentual": round(total_impact, 2),
            "impacto_por_classe": impacts_by_class,
            "analise": _generate_scenario_analysis(scenario, total_impact, impacts_by_class)
        },
        "timestamp": datetime.now().isoformat()
    }


# ==================== ENDPOINTS - HISTÓRICO ====================

@app.get("/history", tags=["Histórico"])
async def get_analysis_history(
    limit: int = Query(default=10, description="Número máximo de registros")
):
    """
    Retorna histórico de análises realizadas.
    """
    history = storage.load_history()

    # Ordenar por timestamp decrescente e limitar
    history = sorted(history, key=lambda x: x.get('timestamp', ''), reverse=True)[:limit]

    return {
        "success": True,
        "data": history,
        "count": len(history),
        "timestamp": datetime.now().isoformat()
    }


@app.delete("/history", tags=["Histórico"])
async def clear_history():
    """
    Limpa todo o histórico de análises.
    """
    storage.clear_history()

    return {
        "success": True,
        "message": "Histórico limpo com sucesso"
    }


# ==================== ENDPOINTS - PERFIL ====================

@app.get("/profile", tags=["Perfil"])
async def get_user_profile():
    """
    Retorna o perfil do investidor.
    """
    profile = storage.load_user_profile()

    return {
        "success": True,
        "data": profile,
        "timestamp": datetime.now().isoformat()
    }


@app.put("/profile", tags=["Perfil"])
async def update_user_profile(
    perfil_risco: str = Query(..., description="Conservador, Moderado ou Arrojado"),
    horizonte: str = Query(default="Médio prazo (3-5 anos)", description="Horizonte de investimento")
):
    """
    Atualiza o perfil do investidor.
    """
    valid_profiles = ["Conservador", "Moderado", "Arrojado"]

    if perfil_risco not in valid_profiles:
        raise HTTPException(
            status_code=400,
            detail=f"Perfil inválido. Use: {', '.join(valid_profiles)}"
        )

    profile = {
        "perfil_risco": perfil_risco,
        "horizonte_investimento": horizonte,
        "atualizado_em": datetime.now().isoformat()
    }

    storage.save_user_profile(profile)

    return {
        "success": True,
        "message": "Perfil atualizado",
        "data": profile
    }


# ==================== ENDPOINT GPT ESPECIAL ====================

@app.get("/gpt/context", tags=["GPT"])
async def get_gpt_context():
    """
    Endpoint especial que retorna todo o contexto necessário
    para um GPT customizado fazer análises personalizadas.

    Este é o principal endpoint a ser usado pelo GPT Actions.
    Retorna:
    - Portfólio completo com análises
    - Perfil do investidor
    - Dados de mercado atuais
    - Métricas e recomendações
    """
    portfolio = storage.load_portfolio()
    user_profile = storage.load_user_profile()

    # Obter análise completa se houver portfólio
    portfolio_analysis = None
    if portfolio:
        summary = generate_portfolio_summary(portfolio)
        expected_return = summary["retorno_esperado"]
        benchmarks = compare_with_benchmarks(expected_return)

        portfolio_analysis = {
            "valor_total": format_currency(summary["valor_total"]),
            "num_ativos": summary["num_ativos"],
            "alocacao": summary["alocacao"],
            "risco": {
                "score": summary["score_risco"],
                "nivel": summary["nivel_risco"]["nivel"],
                "descricao": summary["nivel_risco"]["descricao"]
            },
            "diversificacao_score": summary["score_diversificacao"],
            "retorno_esperado": f"{expected_return}%",
            "vs_benchmarks": {
                "vs_CDI": f"{benchmarks['CDI']['diferenca']:+.2f}%",
                "vs_IBOV": f"{benchmarks['IBOVESPA']['diferenca']:+.2f}%",
                "vs_IFIX": f"{benchmarks['IFIX']['diferenca']:+.2f}%",
            }
        }

    # Tentar obter índices de mercado
    try:
        indices = get_brazilian_indices()
    except:
        indices = {"SELIC": 11.75}  # Fallback

    context = {
        "usuario": {
            "perfil_risco": user_profile.get("perfil_risco", "Não definido"),
            "horizonte": user_profile.get("horizonte_investimento", "Não definido")
        },
        "portfolio": {
            "tem_portfolio": len(portfolio) > 0,
            "ativos": portfolio,
            "analise": portfolio_analysis
        },
        "mercado": {
            "indices": indices,
            "data_consulta": datetime.now().strftime("%d/%m/%Y %H:%M")
        },
        "instrucoes_gpt": """
        Use estes dados para:
        1. Responder perguntas sobre o portfólio do usuário
        2. Fazer análises personalizadas considerando o perfil de risco
        3. Sugerir melhorias na alocação
        4. Comparar performance com benchmarks
        5. Alertar sobre riscos de concentração
        6. Recomendar diversificação quando necessário
        """
    }

    return {
        "success": True,
        "data": context,
        "timestamp": datetime.now().isoformat()
    }


# ==================== FUNÇÕES AUXILIARES ====================

def _get_allocation_recommendation(current_allocation: Dict, profile: str) -> Dict:
    """Gera recomendação de alocação baseada no perfil"""
    ideal_allocations = {
        "Conservador": {
            "Renda Fixa": {"min": 70, "max": 100},
            "Ações": {"min": 0, "max": 15},
            "FIIs": {"min": 0, "max": 15},
            "Criptomoedas": {"min": 0, "max": 0},
        },
        "Moderado": {
            "Renda Fixa": {"min": 40, "max": 60},
            "Ações": {"min": 20, "max": 40},
            "FIIs": {"min": 10, "max": 20},
            "Criptomoedas": {"min": 0, "max": 5},
        },
        "Arrojado": {
            "Renda Fixa": {"min": 10, "max": 30},
            "Ações": {"min": 40, "max": 70},
            "FIIs": {"min": 10, "max": 20},
            "Criptomoedas": {"min": 0, "max": 15},
        }
    }

    ideal = ideal_allocations.get(profile, ideal_allocations["Moderado"])

    recommendations = []
    for asset_class, limits in ideal.items():
        current = current_allocation.get(asset_class, 0)

        if current < limits["min"]:
            recommendations.append(
                f"Aumentar {asset_class}: atual {current:.1f}%, ideal mín. {limits['min']}%"
            )
        elif current > limits["max"]:
            recommendations.append(
                f"Reduzir {asset_class}: atual {current:.1f}%, ideal máx. {limits['max']}%"
            )

    return {
        "perfil": profile,
        "alocacao_ideal": ideal,
        "recomendacoes": recommendations if recommendations else ["Alocação adequada ao perfil"]
    }


def _generate_scenario_analysis(scenario: ScenarioSimulation, total_impact: float, impacts: Dict) -> str:
    """Gera análise textual do cenário simulado"""
    analysis_parts = []

    if abs(total_impact) < 1:
        analysis_parts.append("O cenário simulado teria impacto limitado na carteira.")
    elif total_impact > 0:
        analysis_parts.append(f"O cenário seria positivo para a carteira (+{total_impact:.1f}%).")
    else:
        analysis_parts.append(f"O cenário seria negativo para a carteira ({total_impact:.1f}%).")

    # Identificar classe mais impactada
    max_impact_class = max(impacts.items(), key=lambda x: abs(x[1]["percentual_impacto"]))
    min_impact_class = min(impacts.items(), key=lambda x: x[1]["percentual_impacto"])

    if max_impact_class[1]["percentual_impacto"] > 0:
        analysis_parts.append(
            f"Classe mais beneficiada: {max_impact_class[0]} "
            f"(+{max_impact_class[1]['percentual_impacto']:.1f}%)."
        )

    if min_impact_class[1]["percentual_impacto"] < 0:
        analysis_parts.append(
            f"Classe mais impactada negativamente: {min_impact_class[0]} "
            f"({min_impact_class[1]['percentual_impacto']:.1f}%)."
        )

    return " ".join(analysis_parts)


# ==================== MAIN ====================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
