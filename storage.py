"""
Sistema de Storage Persistente
"""
import json
import os
from datetime import datetime
from typing import Dict, List, Any
import streamlit as st

class StorageManager:
    """Gerencia armazenamento persistente de dados"""

    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        self._ensure_data_dir()

    def _ensure_data_dir(self):
        """Garante que o diretório de dados existe"""
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)

    def _get_file_path(self, filename: str) -> str:
        """Retorna caminho completo do arquivo"""
        return os.path.join(self.data_dir, filename)

    def save_json(self, filename: str, data: Any):
        """Salva dados em JSON"""
        filepath = self._get_file_path(filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load_json(self, filename: str, default: Any = None) -> Any:
        """Carrega dados de JSON"""
        filepath = self._get_file_path(filename)
        if not os.path.exists(filepath):
            return default
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)

    # Carteira
    def save_portfolio(self, portfolio: List[Dict]):
        """Salva carteira de investimentos"""
        self.save_json('portfolio.json', portfolio)

    def load_portfolio(self) -> List[Dict]:
        """Carrega carteira de investimentos"""
        return self.load_json('portfolio.json', default=[])

    # Histórico
    def save_analysis(self, analysis: Dict):
        """Salva análise no histórico"""
        history = self.load_history()
        analysis['timestamp'] = datetime.now().isoformat()
        analysis['id'] = len(history) + 1
        history.append(analysis)
        self.save_json('history.json', history)

    def load_history(self) -> List[Dict]:
        """Carrega histórico de análises"""
        return self.load_json('history.json', default=[])

    def clear_history(self):
        """Limpa histórico"""
        self.save_json('history.json', [])

    # Cenários
    def save_scenario(self, scenario: Dict):
        """Salva cenário simulado"""
        scenarios = self.load_scenarios()
        scenario['timestamp'] = datetime.now().isoformat()
        scenario['id'] = len(scenarios) + 1
        scenarios.append(scenario)
        self.save_json('scenarios.json', scenarios)

    def load_scenarios(self) -> List[Dict]:
        """Carrega cenários salvos"""
        return self.load_json('scenarios.json', default=[])

    # Configurações do usuário
    def save_user_profile(self, profile: Dict):
        """Salva perfil do usuário"""
        self.save_json('user_profile.json', profile)

    def load_user_profile(self) -> Dict:
        """Carrega perfil do usuário"""
        default_profile = {
            "perfil_risco": "Moderado",
            "objetivos": [],
            "horizonte_investimento": "Médio prazo (3-5 anos)"
        }
        return self.load_json('user_profile.json', default=default_profile)


def init_session_state():
    """Inicializa estado da sessão Streamlit"""
    if 'storage' not in st.session_state:
        st.session_state.storage = StorageManager()

    if 'portfolio' not in st.session_state:
        st.session_state.portfolio = st.session_state.storage.load_portfolio()

    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = []

    if 'user_profile' not in st.session_state:
        st.session_state.user_profile = st.session_state.storage.load_user_profile()
