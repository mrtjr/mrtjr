"""
Funções Auxiliares
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import yfinance as yf


# ==================== DADOS DE MERCADO ====================

def get_market_data(ticker: str, period: str = "1mo") -> Optional[pd.DataFrame]:
    """Obtém dados de mercado via yfinance"""
    try:
        asset = yf.Ticker(ticker)
        df = asset.history(period=period)
        return df
    except Exception as e:
        print(f"Erro ao obter dados de {ticker}: {str(e)}")
        return None


def get_current_price(ticker: str) -> Optional[float]:
    """Obtém preço atual de um ativo"""
    try:
        asset = yf.Ticker(ticker)
        data = asset.history(period="1d")
        if not data.empty:
            return float(data['Close'].iloc[-1])
        return None
    except Exception as e:
        print(f"Erro ao obter preço de {ticker}: {str(e)}")
        return None


def get_brazilian_indices() -> Dict[str, float]:
    """Obtém cotações dos principais índices brasileiros"""
    indices = {
        "IBOV": "^BVSP",      # Ibovespa
        "IFIX": "IFIX.SA",    # IFIX (aprox.)
        "SELIC": None,        # Taxa Selic (não disponível via yfinance)
    }

    results = {}
    for name, ticker in indices.items():
        if ticker:
            price = get_current_price(ticker)
            if price:
                results[name] = price
        else:
            # Para Selic, retornar valor estimado
            results["SELIC"] = 11.75  # Atualizar conforme necessário

    return results


# ==================== CÁLCULOS FINANCEIROS ====================

def calculate_portfolio_value(portfolio: List[Dict]) -> float:
    """Calcula valor total da carteira"""
    total = 0.0
    for asset in portfolio:
        quantity = asset.get('quantidade', 0)
        price = asset.get('preco_medio', 0)
        total += quantity * price
    return total


def calculate_asset_allocation(portfolio: List[Dict]) -> Dict[str, float]:
    """Calcula alocação por classe de ativo"""
    total = calculate_portfolio_value(portfolio)
    if total == 0:
        return {}

    allocation = {}
    for asset in portfolio:
        asset_class = asset.get('classe', 'Outros')
        value = asset.get('quantidade', 0) * asset.get('preco_medio', 0)
        percentage = (value / total) * 100

        if asset_class in allocation:
            allocation[asset_class] += percentage
        else:
            allocation[asset_class] = percentage

    return allocation


def calculate_risk_score(portfolio: List[Dict], user_profile: Dict) -> float:
    """Calcula score de risco da carteira (0-10)"""
    if not portfolio:
        return 0.0

    # Pesos de risco por classe de ativo
    risk_weights = {
        "Renda Fixa": 1.0,
        "Ações": 7.0,
        "FIIs": 5.0,
        "Criptomoedas": 10.0,
        "Fundos": 4.0,
        "Outros": 5.0
    }

    allocation = calculate_asset_allocation(portfolio)
    weighted_risk = 0.0

    for asset_class, percentage in allocation.items():
        weight = risk_weights.get(asset_class, 5.0)
        weighted_risk += (percentage / 100) * weight

    return round(weighted_risk, 2)


def calculate_expected_return(portfolio: List[Dict]) -> float:
    """Calcula retorno esperado aproximado da carteira (anual %)"""
    # Retornos esperados aproximados por classe
    expected_returns = {
        "Renda Fixa": 0.12,      # ~12% ao ano
        "Ações": 0.15,           # ~15% ao ano
        "FIIs": 0.10,            # ~10% ao ano
        "Criptomoedas": 0.30,    # ~30% ao ano (alta volatilidade)
        "Fundos": 0.13,          # ~13% ao ano
        "Outros": 0.10
    }

    allocation = calculate_asset_allocation(portfolio)
    weighted_return = 0.0

    for asset_class, percentage in allocation.items():
        expected_ret = expected_returns.get(asset_class, 0.10)
        weighted_return += (percentage / 100) * expected_ret

    return round(weighted_return * 100, 2)  # Retorna em %


def calculate_diversification_score(portfolio: List[Dict]) -> float:
    """Calcula score de diversificação (0-10)"""
    if not portfolio:
        return 0.0

    # Número de ativos
    num_assets = len(portfolio)

    # Distribuição por classe
    allocation = calculate_asset_allocation(portfolio)
    num_classes = len(allocation)

    # Concentração (índice Herfindahl-Hirschman)
    hhi = sum((pct / 100) ** 2 for pct in allocation.values())

    # Score baseado em múltiplos fatores
    asset_score = min(num_assets / 10 * 5, 5)  # Máx 5 pontos
    class_score = min(num_classes / 4 * 3, 3)  # Máx 3 pontos
    concentration_score = (1 - hhi) * 2         # Máx 2 pontos

    total_score = asset_score + class_score + concentration_score
    return round(min(total_score, 10), 2)


# ==================== FORMATAÇÃO ====================

def format_currency(value: float) -> str:
    """Formata valor como moeda brasileira"""
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def format_percentage(value: float) -> str:
    """Formata valor como porcentagem"""
    return f"{value:.2f}%"


def format_date(date_str: str) -> str:
    """Formata data ISO para formato brasileiro"""
    try:
        dt = datetime.fromisoformat(date_str)
        return dt.strftime("%d/%m/%Y %H:%M")
    except:
        return date_str


# ==================== VALIDAÇÃO ====================

def validate_portfolio_asset(asset: Dict) -> tuple[bool, str]:
    """Valida dados de um ativo"""
    required_fields = ['ticker', 'nome', 'classe', 'quantidade', 'preco_medio']

    for field in required_fields:
        if field not in asset:
            return False, f"Campo obrigatório ausente: {field}"

    if asset['quantidade'] <= 0:
        return False, "Quantidade deve ser maior que zero"

    if asset['preco_medio'] <= 0:
        return False, "Preço médio deve ser maior que zero"

    return True, "OK"


def get_asset_class_emoji(asset_class: str) -> str:
    """Retorna emoji para classe de ativo"""
    emojis = {
        "Renda Fixa": "🏦",
        "Ações": "📈",
        "FIIs": "🏢",
        "Criptomoedas": "₿",
        "Fundos": "💼",
        "Outros": "📊"
    }
    return emojis.get(asset_class, "📊")


def get_risk_level_info(risk_score: float) -> Dict:
    """Retorna informações sobre nível de risco"""
    if risk_score <= 3:
        return {
            "nivel": "Baixo",
            "cor": "green",
            "emoji": "🟢",
            "descricao": "Carteira conservadora com baixo risco"
        }
    elif risk_score <= 6:
        return {
            "nivel": "Médio",
            "cor": "orange",
            "emoji": "🟡",
            "descricao": "Carteira moderada com risco equilibrado"
        }
    else:
        return {
            "nivel": "Alto",
            "cor": "red",
            "emoji": "🔴",
            "descricao": "Carteira arrojada com alto risco"
        }


# ==================== BENCHMARKS ====================

def compare_with_benchmarks(portfolio_return: float) -> Dict:
    """Compara retorno da carteira com benchmarks"""
    # Retornos aproximados dos benchmarks (anual %)
    benchmarks = {
        "CDI": 11.75,
        "IBOVESPA": 15.20,
        "IFIX": 9.80,
        "Poupança": 7.50
    }

    comparisons = {}
    for name, benchmark_return in benchmarks.items():
        diff = portfolio_return - benchmark_return
        comparisons[name] = {
            "retorno": benchmark_return,
            "diferenca": diff,
            "superior": diff > 0
        }

    return comparisons


# ==================== RELATÓRIOS ====================

def generate_portfolio_summary(portfolio: List[Dict]) -> Dict:
    """Gera resumo completo da carteira"""
    total_value = calculate_portfolio_value(portfolio)
    allocation = calculate_asset_allocation(portfolio)
    risk_score = calculate_risk_score(portfolio, {})
    diversification = calculate_diversification_score(portfolio)
    expected_return = calculate_expected_return(portfolio)

    return {
        "valor_total": total_value,
        "num_ativos": len(portfolio),
        "alocacao": allocation,
        "score_risco": risk_score,
        "score_diversificacao": diversification,
        "retorno_esperado": expected_return,
        "nivel_risco": get_risk_level_info(risk_score)
    }
