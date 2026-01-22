"""
Sistema Multi-Agente com Claude API
"""
from anthropic import Anthropic
import streamlit as st
from typing import List, Dict, Optional
import config
import json
import requests
from datetime import datetime


class Agent:
    """Classe base para agentes especializados"""

    def __init__(self, agent_type: str):
        if agent_type not in config.AGENTS_CONFIG:
            raise ValueError(f"Tipo de agente inválido: {agent_type}")

        self.agent_config = config.AGENTS_CONFIG[agent_type]
        self.name = self.agent_config["name"]
        self.role = self.agent_config["role"]
        self.temperature = self.agent_config["temperature"]
        self.web_search = self.agent_config["web_search"]
        self.system_prompt = self.agent_config["system_prompt"]

        # Inicializar cliente Anthropic
        if not config.ANTHROPIC_API_KEY:
            raise ValueError("ANTHROPIC_API_KEY não configurada no arquivo .env")
        self.client = Anthropic(api_key=config.ANTHROPIC_API_KEY)

    def _search_web(self, query: str) -> str:
        """Realiza busca na web (simulado se API não disponível)"""
        if not config.BRAVE_API_KEY:
            return f"[Simulação de busca web para: {query}]\nInformações atualizadas sobre {query} baseadas em dados de mercado."

        # Implementação real com Brave Search API seria aqui
        try:
            # Placeholder para integração real
            return f"[Resultado de busca web para: {query}]"
        except Exception as e:
            return f"[Erro na busca web: {str(e)}]"

    def analyze(self, prompt: str, context: Optional[Dict] = None) -> str:
        """Analisa uma requisição e retorna resposta"""

        # Construir mensagens
        messages = []

        # Adicionar contexto se fornecido
        if context:
            context_str = json.dumps(context, ensure_ascii=False, indent=2)
            messages.append({
                "role": "user",
                "content": f"Contexto adicional:\n{context_str}\n\n"
            })

        # Se web search habilitado, fazer busca
        if self.web_search and context and context.get('enable_web_search', True):
            search_query = prompt[:200]  # Limitar tamanho da query
            web_results = self._search_web(search_query)
            messages.append({
                "role": "user",
                "content": f"Informações da web:\n{web_results}\n\n"
            })

        # Adicionar prompt principal
        messages.append({
            "role": "user",
            "content": prompt
        })

        # Fazer requisição para Claude
        try:
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=4096,
                temperature=self.temperature,
                system=self.system_prompt,
                messages=messages
            )

            return response.content[0].text

        except Exception as e:
            return f"Erro ao processar análise: {str(e)}"


class MultiAgentOrchestrator:
    """Orquestrador do sistema multi-agente"""

    def __init__(self):
        self.cio = Agent("cio")
        self.agents = {
            "renda_fixa": Agent("renda_fixa"),
            "renda_variavel": Agent("renda_variavel"),
            "macroeconomico": Agent("macroeconomico"),
            "risco": Agent("risco"),
            "fundos_imobiliarios": Agent("fundos_imobiliarios"),
            "criptomoedas": Agent("criptomoedas"),
            "tecnico": Agent("tecnico")
        }

    def analyze_question(self, question: str, context: Optional[Dict] = None) -> Dict:
        """Analisa pergunta e orquestra agentes"""

        # Passo 1: CIO analisa e decide quais agentes devem trabalhar
        cio_prompt = f"""Analise a seguinte questão/requisição do usuário:

"{question}"

Determine quais agentes especializados devem trabalhar nesta análise.
Retorne em formato JSON:
{{
    "agents_needed": ["lista", "de", "agentes"],
    "reasoning": "justificativa da escolha",
    "analysis_type": "tipo de análise (ex: consulta, análise_carteira, cenário, relatório)"
}}

Agentes disponíveis: renda_fixa, renda_variavel, macroeconomico, risco, fundos_imobiliarios, criptomoedas, tecnico
"""

        cio_analysis = self.cio.analyze(cio_prompt, context)

        # Extrair decisão do CIO (parsing simplificado)
        agents_needed = self._extract_agents_from_cio_response(cio_analysis)

        # Passo 2: Agentes especializados analisam
        specialist_analyses = {}
        for agent_type in agents_needed:
            if agent_type in self.agents:
                agent = self.agents[agent_type]
                specialist_prompt = f"""Como {agent.role}, analise a seguinte requisição:

"{question}"

Forneça sua análise especializada, considerando:
- Sua área de expertise
- Dados e tendências atuais de mercado
- Riscos e oportunidades
- Recomendações práticas
"""
                specialist_analyses[agent_type] = agent.analyze(specialist_prompt, context)

        # Passo 3: CIO sintetiza resposta final
        synthesis_prompt = f"""Baseado nas análises dos especialistas, sintetize uma resposta completa e acionável.

Questão original: "{question}"

Análises dos especialistas:
{json.dumps(specialist_analyses, ensure_ascii=False, indent=2)}

Forneça uma resposta que:
1. Responda diretamente à questão do usuário
2. Integre insights dos especialistas de forma coesa
3. Seja clara, objetiva e educativa
4. Inclua recomendações práticas quando apropriado
5. Destaque riscos importantes
"""

        final_response = self.cio.analyze(synthesis_prompt, context)

        return {
            "question": question,
            "agents_used": agents_needed,
            "cio_initial_analysis": cio_analysis,
            "specialist_analyses": specialist_analyses,
            "final_response": final_response,
            "timestamp": datetime.now().isoformat()
        }

    def _extract_agents_from_cio_response(self, response: str) -> List[str]:
        """Extrai lista de agentes da resposta do CIO"""
        # Parsing simplificado - tenta encontrar JSON
        try:
            # Procura por JSON na resposta
            start = response.find('{')
            end = response.rfind('}') + 1
            if start >= 0 and end > start:
                json_str = response[start:end]
                data = json.loads(json_str)
                return data.get('agents_needed', [])
        except:
            pass

        # Fallback: análise por palavras-chave
        agents = []
        agent_keywords = {
            "renda_fixa": ["renda fixa", "tesouro", "cdb", "lci", "lca", "selic", "juros"],
            "renda_variavel": ["ações", "bolsa", "ibovespa", "ação", "dividendo"],
            "macroeconomico": ["macro", "econômico", "pib", "inflação", "copom"],
            "risco": ["risco", "volatilidade", "diversificação", "var"],
            "fundos_imobiliarios": ["fii", "imobiliário", "fundos imobiliários"],
            "criptomoedas": ["cripto", "bitcoin", "btc", "ethereum"],
            "tecnico": ["técnica", "gráfico", "suporte", "resistência", "indicador"]
        }

        response_lower = response.lower()
        for agent, keywords in agent_keywords.items():
            if any(keyword in response_lower for keyword in keywords):
                agents.append(agent)

        # Se nenhum agente identificado, usar alguns padrão
        if not agents:
            agents = ["macroeconomico", "risco", "renda_variavel"]

        return agents

    def analyze_portfolio(self, portfolio: List[Dict], user_profile: Dict) -> Dict:
        """Análise completa de carteira com todos os agentes"""

        context = {
            "portfolio": portfolio,
            "user_profile": user_profile,
            "enable_web_search": True
        }

        # Todos os agentes analisam a carteira
        analyses = {}

        for agent_type, agent in self.agents.items():
            prompt = f"""Analise a seguinte carteira de investimentos do ponto de vista da sua especialidade ({agent.role}):

Carteira:
{json.dumps(portfolio, ensure_ascii=False, indent=2)}

Perfil do investidor:
{json.dumps(user_profile, ensure_ascii=False, indent=2)}

Forneça:
1. Análise da alocação atual relacionada à sua área
2. Identificação de riscos e oportunidades
3. Recomendações específicas
4. Score de 0-10 para a carteira na sua área de análise
"""
            analyses[agent_type] = agent.analyze(prompt, context)

        # CIO sintetiza
        synthesis_prompt = f"""Como CIO, sintetize as análises da carteira em um relatório executivo completo.

Análises dos especialistas:
{json.dumps(analyses, ensure_ascii=False, indent=2)}

Forneça:
1. Resumo executivo
2. Score geral de risco (0-10)
3. Principais pontos fortes
4. Principais riscos
5. Recomendações prioritárias
6. Ações sugeridas
"""

        final_synthesis = self.cio.analyze(synthesis_prompt, context)

        return {
            "portfolio": portfolio,
            "specialist_analyses": analyses,
            "executive_summary": final_synthesis,
            "timestamp": datetime.now().isoformat()
        }

    def simulate_scenario(self, scenario_params: Dict, portfolio: List[Dict]) -> Dict:
        """Simula cenário 'E se...' """

        context = {
            "scenario": scenario_params,
            "portfolio": portfolio,
            "enable_web_search": True
        }

        # Agentes relevantes para cenários macroeconômicos
        relevant_agents = ["macroeconomico", "risco", "renda_fixa", "renda_variavel"]

        analyses = {}
        for agent_type in relevant_agents:
            agent = self.agents[agent_type]
            prompt = f"""Analise o impacto do seguinte cenário na carteira, considerando sua especialidade ({agent.role}):

Cenário:
{json.dumps(scenario_params, ensure_ascii=False, indent=2)}

Carteira:
{json.dumps(portfolio, ensure_ascii=False, indent=2)}

Forneça:
1. Impacto esperado nos ativos da sua área
2. Magnitude do impacto (baixo/médio/alto)
3. Recomendações de ajuste
"""
            analyses[agent_type] = agent.analyze(prompt, context)

        # CIO sintetiza
        synthesis_prompt = f"""Sintetize o impacto do cenário na carteira:

Análises:
{json.dumps(analyses, ensure_ascii=False, indent=2)}

Forneça análise completa do impacto e recomendações.
"""

        final_analysis = self.cio.analyze(synthesis_prompt, context)

        return {
            "scenario": scenario_params,
            "analyses": analyses,
            "impact_summary": final_analysis,
            "timestamp": datetime.now().isoformat()
        }


def get_orchestrator() -> MultiAgentOrchestrator:
    """Retorna instância do orquestrador (singleton no session state)"""
    if 'orchestrator' not in st.session_state:
        st.session_state.orchestrator = MultiAgentOrchestrator()
    return st.session_state.orchestrator
