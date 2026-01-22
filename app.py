"""
Sistema Multi-Agente Financeiro
Aplicação Streamlit Principal
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import config
from storage import init_session_state, StorageManager
from agents import get_orchestrator
import utils


# ==================== CONFIGURAÇÃO DA PÁGINA ====================

st.set_page_config(
    page_title=config.UI_CONFIG["page_title"],
    page_icon=config.UI_CONFIG["page_icon"],
    layout=config.UI_CONFIG["layout"]
)

# Inicializar session state
init_session_state()


# ==================== HEADER ====================

def render_header():
    """Renderiza cabeçalho da aplicação"""
    st.title("💰 Sistema Multi-Agente Financeiro")
    st.markdown("**8 Agentes de IA trabalhando para suas decisões de investimento**")

    # Verificar se API key está configurada
    if not config.ANTHROPIC_API_KEY:
        st.error("⚠️ Configure sua ANTHROPIC_API_KEY no arquivo .env")
        st.stop()

    st.markdown("---")


# ==================== ABA 1: CHAT ====================

def render_chat_tab():
    """Aba de Chat com os agentes"""
    st.header("💬 Chat com os Agentes")
    st.markdown("Faça perguntas sobre investimentos, mercado financeiro ou sua carteira. O CIO irá orquestrar os agentes especializados para responder.")

    # Área de chat
    chat_container = st.container()

    with chat_container:
        # Exibir histórico de chat
        for message in st.session_state.chat_history:
            if message["role"] == "user":
                with st.chat_message("user"):
                    st.write(message["content"])
            else:
                with st.chat_message("assistant"):
                    st.write(message["content"])
                    if "agents_used" in message:
                        with st.expander("🤖 Agentes que trabalharam nesta análise"):
                            for agent in message["agents_used"]:
                                agent_config = config.AGENTS_CONFIG.get(agent, {})
                                st.write(f"- **{agent_config.get('name', agent)}**: {agent_config.get('description', '')}")

    # Input de mensagem
    user_input = st.chat_input("Digite sua pergunta...")

    if user_input:
        # Adicionar mensagem do usuário ao histórico
        st.session_state.chat_history.append({
            "role": "user",
            "content": user_input
        })

        # Mostrar mensagem do usuário
        with st.chat_message("user"):
            st.write(user_input)

        # Processar com orquestrador
        with st.chat_message("assistant"):
            with st.spinner("🤔 Analisando e consultando agentes especializados..."):
                orchestrator = get_orchestrator()

                # Adicionar contexto da carteira se disponível
                context = None
                if st.session_state.portfolio:
                    context = {
                        "portfolio": st.session_state.portfolio,
                        "user_profile": st.session_state.user_profile
                    }

                result = orchestrator.analyze_question(user_input, context)

                # Exibir resposta
                st.write(result["final_response"])

                # Mostrar agentes utilizados
                with st.expander("🤖 Agentes que trabalharam nesta análise"):
                    for agent in result["agents_used"]:
                        agent_config = config.AGENTS_CONFIG.get(agent, {})
                        st.write(f"- **{agent_config.get('name', agent)}**: {agent_config.get('description', '')}")

                # Salvar no histórico
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": result["final_response"],
                    "agents_used": result["agents_used"]
                })

                # Salvar análise no storage
                st.session_state.storage.save_analysis({
                    "type": "chat",
                    "question": user_input,
                    "response": result["final_response"],
                    "agents_used": result["agents_used"]
                })

        st.rerun()


# ==================== ABA 2: CARTEIRA ====================

def render_portfolio_tab():
    """Aba de Gerenciamento de Carteira"""
    st.header("💼 Minha Carteira de Investimentos")

    # Duas colunas: gerenciamento e visualização
    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("➕ Adicionar Ativo")

        with st.form("add_asset_form"):
            ticker = st.text_input("Ticker/Código", placeholder="Ex: PETR4, ITUB4, HASH11")
            nome = st.text_input("Nome do Ativo", placeholder="Ex: Petrobras PN")
            classe = st.selectbox("Classe de Ativo", [
                "Renda Fixa",
                "Ações",
                "FIIs",
                "Criptomoedas",
                "Fundos",
                "Outros"
            ])
            quantidade = st.number_input("Quantidade", min_value=0.0, value=100.0, step=1.0)
            preco_medio = st.number_input("Preço Médio (R$)", min_value=0.0, value=10.0, step=0.01)

            submitted = st.form_submit_button("Adicionar à Carteira")

            if submitted:
                new_asset = {
                    "ticker": ticker.upper(),
                    "nome": nome,
                    "classe": classe,
                    "quantidade": quantidade,
                    "preco_medio": preco_medio,
                    "data_adicao": datetime.now().isoformat()
                }

                is_valid, message = utils.validate_portfolio_asset(new_asset)

                if is_valid:
                    st.session_state.portfolio.append(new_asset)
                    st.session_state.storage.save_portfolio(st.session_state.portfolio)
                    st.success(f"✅ {nome} adicionado à carteira!")
                    st.rerun()
                else:
                    st.error(f"❌ Erro: {message}")

    with col2:
        st.subheader("📊 Visão Geral da Carteira")

        if st.session_state.portfolio:
            summary = utils.generate_portfolio_summary(st.session_state.portfolio)

            # Métricas principais
            col_a, col_b, col_c = st.columns(3)
            with col_a:
                st.metric("Valor Total", utils.format_currency(summary["valor_total"]))
            with col_b:
                st.metric("Nº de Ativos", summary["num_ativos"])
            with col_c:
                risk_info = summary["nivel_risco"]
                st.metric("Risco", f"{risk_info['emoji']} {risk_info['nivel']}")

            # Gráfico de alocação
            if summary["alocacao"]:
                fig = px.pie(
                    values=list(summary["alocacao"].values()),
                    names=list(summary["alocacao"].keys()),
                    title="Alocação por Classe de Ativo"
                )
                st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("📝 Sua carteira está vazia. Adicione ativos para começar!")

    # Tabela de ativos
    st.subheader("📋 Ativos na Carteira")

    if st.session_state.portfolio:
        # Criar DataFrame
        df_data = []
        for i, asset in enumerate(st.session_state.portfolio):
            valor_total = asset["quantidade"] * asset["preco_medio"]
            df_data.append({
                "": i,
                "Ticker": asset["ticker"],
                "Nome": asset["nome"],
                "Classe": f"{utils.get_asset_class_emoji(asset['classe'])} {asset['classe']}",
                "Quantidade": asset["quantidade"],
                "Preço Médio": utils.format_currency(asset["preco_medio"]),
                "Valor Total": utils.format_currency(valor_total)
            })

        df = pd.DataFrame(df_data)
        st.dataframe(df, use_container_width=True, hide_index=True)

        # Botões de ação
        col_actions1, col_actions2, col_actions3 = st.columns(3)

        with col_actions1:
            if st.button("🗑️ Limpar Carteira", use_container_width=True):
                st.session_state.portfolio = []
                st.session_state.storage.save_portfolio([])
                st.success("Carteira limpa!")
                st.rerun()

        with col_actions2:
            if st.button("🔄 Atualizar Preços", use_container_width=True):
                st.info("🚧 Funcionalidade em desenvolvimento")

        with col_actions3:
            if st.button("🔍 Analisar Carteira Completa", type="primary", use_container_width=True):
                with st.spinner("🤖 Todos os 7 agentes especializados estão analisando sua carteira..."):
                    orchestrator = get_orchestrator()
                    result = orchestrator.analyze_portfolio(
                        st.session_state.portfolio,
                        st.session_state.user_profile
                    )

                    st.success("✅ Análise concluída!")

                    # Exibir resumo executivo
                    st.markdown("### 📊 Resumo Executivo")
                    st.markdown(result["executive_summary"])

                    # Análises por especialista
                    with st.expander("🔍 Ver Análises Detalhadas por Especialista"):
                        for agent_type, analysis in result["specialist_analyses"].items():
                            agent_config = config.AGENTS_CONFIG.get(agent_type, {})
                            st.markdown(f"#### {agent_config.get('name', agent_type)}")
                            st.markdown(analysis)
                            st.markdown("---")

                    # Salvar no histórico
                    st.session_state.storage.save_analysis({
                        "type": "portfolio_analysis",
                        "portfolio": st.session_state.portfolio,
                        "summary": result["executive_summary"]
                    })

    else:
        st.info("Adicione ativos à sua carteira para vê-los aqui.")


# ==================== ABA 3: RELATÓRIOS ====================

def render_reports_tab():
    """Aba de Relatórios sob Demanda"""
    st.header("📊 Relatórios de Mercado")
    st.markdown("Gere relatórios especializados com análise de múltiplos agentes.")

    report_type = st.selectbox(
        "Escolha o tipo de relatório:",
        [
            "📈 Relatório de Mercado Atual",
            "🌍 Análise Macroeconômica",
            "🎯 Recomendações por Perfil de Risco"
        ]
    )

    if st.button("📄 Gerar Relatório", type="primary", use_container_width=True):
        orchestrator = get_orchestrator()

        with st.spinner("🤖 Gerando relatório com análise de múltiplos agentes..."):
            if "Mercado Atual" in report_type:
                question = """Gere um relatório completo sobre o mercado financeiro brasileiro atual, incluindo:
1. Panorama geral da economia
2. Principais movimentos em renda fixa
3. Destaque de ações e setores
4. Análise de fundos imobiliários
5. Perspectivas e recomendações"""

            elif "Macroeconômica" in report_type:
                question = """Faça uma análise macroeconômica profunda do Brasil, incluindo:
1. Cenário de juros e inflação
2. Política fiscal e dívida pública
3. Câmbio e commodities
4. Riscos e oportunidades
5. Impactos nos investimentos"""

            else:  # Recomendações por perfil
                profile = st.session_state.user_profile.get("perfil_risco", "Moderado")
                question = f"""Forneça recomendações de investimento para um investidor de perfil {profile}, incluindo:
1. Alocação sugerida por classe de ativo
2. Ativos específicos recomendados
3. Estratégias adequadas ao perfil
4. Riscos a evitar
5. Ações prioritárias"""

            result = orchestrator.analyze_question(question, {
                "user_profile": st.session_state.user_profile
            })

            # Exibir relatório
            st.markdown("### 📄 Relatório Gerado")
            st.markdown(result["final_response"])

            # Agentes utilizados
            with st.expander("🤖 Agentes que contribuíram"):
                for agent in result["agents_used"]:
                    agent_config = config.AGENTS_CONFIG.get(agent, {})
                    st.write(f"- **{agent_config.get('name', agent)}**")

            # Botão de download
            st.download_button(
                label="💾 Baixar Relatório (TXT)",
                data=result["final_response"],
                file_name=f"relatorio_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                mime="text/plain"
            )

            # Salvar no histórico
            st.session_state.storage.save_analysis({
                "type": "report",
                "report_type": report_type,
                "content": result["final_response"]
            })


# ==================== ABA 4: CENÁRIOS ====================

def render_scenarios_tab():
    """Aba de Simulação de Cenários"""
    st.header("⚡ Simulador de Cenários")
    st.markdown("Configure cenários 'E se...' e veja o impacto na sua carteira.")

    if not st.session_state.portfolio:
        st.warning("⚠️ Adicione ativos à sua carteira primeiro para simular cenários.")
        return

    st.subheader("🎛️ Configure o Cenário")

    col1, col2, col3 = st.columns(3)

    with col1:
        selic = st.slider("Taxa Selic (%)", min_value=2.0, max_value=20.0, value=11.75, step=0.25)

    with col2:
        dolar = st.slider("Dólar (R$)", min_value=3.0, max_value=8.0, value=5.0, step=0.1)

    with col3:
        ipca = st.slider("IPCA anual (%)", min_value=2.0, max_value=12.0, value=4.5, step=0.5)

    # Descrição do cenário
    st.text_area("Descrição do Cenário (opcional)", placeholder="Ex: Cenário de crise internacional com fuga de capital...")

    if st.button("🔮 Simular Impacto", type="primary", use_container_width=True):
        scenario_params = {
            "selic": selic,
            "dolar": dolar,
            "ipca": ipca,
            "descricao": "Cenário personalizado"
        }

        with st.spinner("🤖 Agentes analisando impacto do cenário..."):
            orchestrator = get_orchestrator()
            result = orchestrator.simulate_scenario(
                scenario_params,
                st.session_state.portfolio
            )

            # Exibir resultado
            st.markdown("### 📊 Análise de Impacto")
            st.markdown(result["impact_summary"])

            # Detalhes por agente
            with st.expander("🔍 Ver Análises Detalhadas"):
                for agent_type, analysis in result["analyses"].items():
                    agent_config = config.AGENTS_CONFIG.get(agent_type, {})
                    st.markdown(f"#### {agent_config.get('name', agent_type)}")
                    st.markdown(analysis)
                    st.markdown("---")

            # Salvar cenário
            st.session_state.storage.save_scenario({
                "scenario": scenario_params,
                "impact": result["impact_summary"]
            })

            st.success("✅ Cenário salvo no histórico!")


# ==================== ABA 5: HISTÓRICO ====================

def render_history_tab():
    """Aba de Histórico de Análises"""
    st.header("📈 Histórico de Análises")
    st.markdown("Consulte todas as análises, relatórios e cenários passados.")

    history = st.session_state.storage.load_history()

    if not history:
        st.info("📝 Nenhuma análise no histórico ainda. Use o sistema para começar!")
        return

    # Filtros
    col1, col2 = st.columns([3, 1])

    with col1:
        filter_type = st.multiselect(
            "Filtrar por tipo:",
            ["chat", "portfolio_analysis", "report", "scenario"],
            default=["chat", "portfolio_analysis", "report", "scenario"]
        )

    with col2:
        if st.button("🗑️ Limpar Histórico"):
            st.session_state.storage.clear_history()
            st.success("Histórico limpo!")
            st.rerun()

    # Exibir histórico
    filtered_history = [h for h in history if h.get("type") in filter_type]

    st.write(f"**{len(filtered_history)} registros encontrados**")

    for item in reversed(filtered_history):  # Mais recente primeiro
        timestamp = item.get("timestamp", "")
        item_type = item.get("type", "unknown")

        # Ícone por tipo
        type_icons = {
            "chat": "💬",
            "portfolio_analysis": "💼",
            "report": "📊",
            "scenario": "⚡"
        }
        icon = type_icons.get(item_type, "📄")

        with st.expander(f"{icon} {item_type.replace('_', ' ').title()} - {utils.format_date(timestamp)}"):
            if item_type == "chat":
                st.markdown(f"**Pergunta:** {item.get('question', '')}")
                st.markdown(f"**Resposta:** {item.get('response', '')}")
                if "agents_used" in item:
                    st.write(f"**Agentes:** {', '.join(item['agents_used'])}")

            elif item_type == "portfolio_analysis":
                st.markdown(item.get("summary", ""))

            elif item_type == "report":
                st.markdown(f"**Tipo:** {item.get('report_type', '')}")
                st.markdown(item.get("content", ""))

            elif item_type == "scenario":
                scenario = item.get("scenario", {})
                st.write(f"**Selic:** {scenario.get('selic')}% | **Dólar:** R$ {scenario.get('dolar')} | **IPCA:** {scenario.get('ipca')}%")
                st.markdown(item.get("impact", ""))


# ==================== ABA 6: EDUCAÇÃO ====================

def render_education_tab():
    """Aba de Educação Financeira"""
    st.header("📚 Educação Financeira")
    st.markdown("Aprenda sobre investimentos e como usar o sistema.")

    tabs = st.tabs([
        "🎓 Conceitos Básicos",
        "🤖 Como Funcionam os Agentes",
        "💡 Dicas de Uso",
        "📖 Glossário"
    ])

    with tabs[0]:
        st.subheader("Conceitos Básicos de Investimento")

        with st.expander("💰 Classes de Ativos"):
            st.markdown("""
**Renda Fixa**: Investimentos com retorno previsível (Tesouro Direto, CDBs, LCI/LCA)
- Menor risco
- Retorno geralmente atrelado a índices (Selic, IPCA)
- Ideal para reserva de emergência e objetivos de curto prazo

**Renda Variável (Ações)**: Participação em empresas listadas na bolsa
- Maior risco e potencial de retorno
- Dividendos e valorização
- Exige análise e acompanhamento

**Fundos Imobiliários (FIIs)**: Fundos que investem em imóveis ou títulos imobiliários
- Renda passiva mensal
- Exposição ao mercado imobiliário
- Isenção de IR nos rendimentos

**Criptomoedas**: Ativos digitais descentralizados
- Altíssima volatilidade
- Tecnologia blockchain
- Requer cautela e estudo
            """)

        with st.expander("📊 Perfis de Investidor"):
            st.markdown("""
**Conservador**: 80-100% renda fixa
- Prioriza segurança
- Aceita retornos menores
- Baixa tolerância a perdas

**Moderado**: 50-70% renda fixa, 30-50% renda variável
- Equilibra risco e retorno
- Diversificação balanceada
- Perfil mais comum

**Arrojado**: 70-100% renda variável
- Busca máximo retorno
- Aceita volatilidade
- Horizonte de longo prazo
            """)

        with st.expander("🎯 Diversificação"):
            st.markdown("""
**Por que diversificar?**
- Reduz risco específico
- Suaviza volatilidade
- Melhora relação risco/retorno

**Como diversificar:**
1. Entre classes de ativos
2. Dentro de cada classe
3. Setores diferentes
4. Prazos variados
            """)

    with tabs[1]:
        st.subheader("🤖 Sistema Multi-Agente")

        st.markdown("""
Este sistema utiliza **8 agentes especializados** baseados em IA (Claude da Anthropic):
        """)

        for agent_key, agent_config in config.AGENTS_CONFIG.items():
            with st.expander(f"{agent_config['name']}"):
                st.markdown(f"**Papel:** {agent_config['role']}")
                st.markdown(f"**Temperatura:** {agent_config['temperature']}")
                st.markdown(f"**Web Search:** {'✅ Habilitado' if agent_config['web_search'] else '❌ Desabilitado'}")
                st.markdown(f"\n**Descrição:** {agent_config['description']}")

        st.markdown("---")
        st.markdown("""
### Como Funciona o Fluxo de Análise:

1. **Você faz uma pergunta** no chat ou solicita análise
2. **CIO analisa** e identifica quais agentes especializados devem trabalhar
3. **Agentes especializados** fazem suas análises em paralelo
4. **CIO sintetiza** todas as análises em uma resposta final coesa
5. **Você recebe** uma análise completa e fundamentada
        """)

    with tabs[2]:
        st.subheader("💡 Dicas para Aproveitar o Sistema")

        st.markdown("""
### 📝 No Chat:
- Faça perguntas específicas e contextualizadas
- Mencione seu perfil de risco quando relevante
- Peça análises comparativas entre ativos
- Solicite explicações sobre conceitos que não entende

### 💼 Na Carteira:
- Mantenha seus ativos atualizados
- Use a análise completa regularmente
- Compare seu risco com seu perfil
- Acompanhe a diversificação

### 📊 Nos Relatórios:
- Gere relatórios periódicos (semanal/mensal)
- Baixe e arquive para comparar evolução
- Use para tomar decisões informadas

### ⚡ Nos Cenários:
- Teste cenários pessimistas (stress test)
- Veja como ativos reagem diferente
- Planeje ajustes preventivos

### 📈 No Histórico:
- Revise decisões passadas
- Aprenda com acertos e erros
- Identifique padrões nas análises
        """)

    with tabs[3]:
        st.subheader("📖 Glossário Financeiro")

        glossary = {
            "CDI": "Certificado de Depósito Interbancário - taxa de referência do mercado",
            "Selic": "Taxa básica de juros da economia brasileira",
            "IPCA": "Índice de inflação oficial do Brasil",
            "P/L": "Preço sobre Lucro - métrica de valuation de ações",
            "P/VP": "Preço sobre Valor Patrimonial",
            "Dividend Yield": "Rendimento de dividendos em relação ao preço da ação",
            "Liquidez": "Facilidade de converter um ativo em dinheiro",
            "Volatilidade": "Grau de variação do preço de um ativo",
            "FGC": "Fundo Garantidor de Créditos - garante até R$ 250 mil por CPF",
            "Benchmark": "Referência para comparar performance de investimentos"
        }

        for term, definition in glossary.items():
            st.markdown(f"**{term}**: {definition}")


# ==================== SIDEBAR ====================

def render_sidebar():
    """Renderiza barra lateral"""
    with st.sidebar:
        st.markdown("### ⚙️ Configurações")

        # Perfil do usuário
        with st.expander("👤 Perfil de Investidor", expanded=False):
            perfil = st.selectbox(
                "Perfil de Risco",
                list(config.PERFIS_INVESTIDOR.keys()),
                index=list(config.PERFIS_INVESTIDOR.keys()).index(
                    st.session_state.user_profile.get("perfil_risco", "Moderado")
                )
            )

            horizonte = st.selectbox(
                "Horizonte de Investimento",
                [
                    "Curto prazo (< 1 ano)",
                    "Médio prazo (1-5 anos)",
                    "Longo prazo (> 5 anos)"
                ],
                index=1
            )

            if st.button("💾 Salvar Perfil"):
                st.session_state.user_profile["perfil_risco"] = perfil
                st.session_state.user_profile["horizonte_investimento"] = horizonte
                st.session_state.storage.save_user_profile(st.session_state.user_profile)
                st.success("Perfil salvo!")

            # Mostrar info do perfil
            perfil_info = config.PERFIS_INVESTIDOR[perfil]
            st.info(f"""
**Risco:** {perfil_info['risco']}
**Alocação sugerida:**
- Renda Fixa: {perfil_info['renda_fixa']}
- Renda Variável: {perfil_info['renda_variavel']}
            """)

        st.markdown("---")

        # Estatísticas
        st.markdown("### 📊 Estatísticas")
        if st.session_state.portfolio:
            summary = utils.generate_portfolio_summary(st.session_state.portfolio)
            st.metric("Valor da Carteira", utils.format_currency(summary["valor_total"]))
            st.metric("Score de Risco", f"{summary['score_risco']}/10")
            st.metric("Diversificação", f"{summary['score_diversificacao']}/10")
        else:
            st.info("Adicione ativos à carteira")

        st.markdown("---")

        # Sobre
        with st.expander("ℹ️ Sobre o Sistema"):
            st.markdown("""
**Sistema Multi-Agente Financeiro**

Desenvolvido com:
- 🤖 Claude API (Anthropic)
- 🎨 Streamlit
- 📊 Análise em tempo real

**8 Agentes Especializados:**
1. CIO (Orquestrador)
2. Analista de Renda Fixa
3. Analista de Renda Variável
4. Analista Macroeconômico
5. Analista de Risco
6. Analista de FIIs
7. Analista de Cripto
8. Analista Técnico

---
Versão 1.0.0
            """)


# ==================== MAIN ====================

def main():
    """Função principal da aplicação"""

    render_header()
    render_sidebar()

    # Tabs principais
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "💬 Chat",
        "💼 Carteira",
        "📊 Relatórios",
        "⚡ Cenários",
        "📈 Histórico",
        "📚 Educação"
    ])

    with tab1:
        render_chat_tab()

    with tab2:
        render_portfolio_tab()

    with tab3:
        render_reports_tab()

    with tab4:
        render_scenarios_tab()

    with tab5:
        render_history_tab()

    with tab6:
        render_education_tab()


if __name__ == "__main__":
    main()
