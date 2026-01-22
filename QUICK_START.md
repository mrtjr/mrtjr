# 🚀 Guia Rápido de Início

## 5 Minutos para Começar

### 1️⃣ Instalação (2 minutos)

```bash
# Clone o repositório
git clone <seu-repositório>
cd mrtjr

# Execute o instalador
chmod +x install.sh
./install.sh
```

Ou manualmente:
```bash
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# OU
venv\Scripts\activate     # Windows

pip install -r requirements.txt
```

### 2️⃣ Configuração (1 minuto)

1. Copie o arquivo de configuração:
   ```bash
   cp .env.example .env
   ```

2. Obtenha sua chave da API:
   - Acesse: https://console.anthropic.com/
   - Crie conta ou faça login
   - Vá em "API Keys" → "Create Key"
   - Copie a chave

3. Edite o arquivo `.env`:
   ```
   ANTHROPIC_API_KEY=sk-ant-api03-xxxxx
   ```

### 3️⃣ Executar (30 segundos)

```bash
streamlit run app.py
```

O sistema abrirá em: http://localhost:8501

### 4️⃣ Primeiro Uso (1-2 minutos)

1. **Configure seu perfil** (sidebar → ⚙️ Configurações)
   - Escolha: Conservador, Moderado ou Arrojado
   - Defina horizonte de investimento
   - Clique em "Salvar Perfil"

2. **Adicione ativos** (aba 💼 Carteira)
   ```
   Exemplo:
   Ticker: PETR4
   Nome: Petrobras PN
   Classe: Ações
   Quantidade: 100
   Preço Médio: 35.50
   ```
   - Clique "Adicionar à Carteira"
   - Adicione mais 2-3 ativos

3. **Faça primeira análise**
   - Clique em "🔍 Analisar Carteira Completa"
   - Aguarde 20-30 segundos
   - Leia o resumo executivo

4. **Explore o Chat** (aba 💬 Chat)
   - Pergunte: "Como está o mercado hoje?"
   - Ou: "Vale a pena investir em FIIs?"

### ✅ Pronto!

Agora você tem:
- ✅ 8 agentes de IA prontos para usar
- ✅ Carteira configurada
- ✅ Primeira análise completa
- ✅ Sistema totalmente operacional

## 💡 Primeiros Passos Recomendados

### Dia 1: Conhecer o Sistema
- [ ] Adicionar 5-10 ativos reais da sua carteira
- [ ] Fazer análise completa
- [ ] Explorar cada aba
- [ ] Ler a aba "📚 Educação"

### Dia 2: Usar Funcionalidades
- [ ] Fazer 3 perguntas no Chat
- [ ] Gerar um Relatório de Mercado
- [ ] Simular um Cenário
- [ ] Revisar Histórico

### Semana 1: Incorporar na Rotina
- [ ] Análise de carteira semanal
- [ ] 2-3 perguntas por dia no Chat
- [ ] Teste de cenários pessimistas
- [ ] Comparar com benchmarks

## 🆘 Problemas Comuns

### "API Key inválida"
- ✅ Verifique se copiou a chave completa
- ✅ Confira se está no arquivo `.env`
- ✅ Formato: `ANTHROPIC_API_KEY=sk-ant-api03-...`

### "Módulo não encontrado"
```bash
pip install -r requirements.txt
```

### "Porta 8501 em uso"
```bash
streamlit run app.py --server.port 8502
```

### Agentes lentos
- Normal: 20-40 segundos por análise completa
- 7 agentes trabalhando em paralelo
- Análises profundas requerem tempo

## 📚 Próximos Passos

1. **Leia o README completo**: Todos os detalhes
2. **Explore a aba Educação**: Aprenda conceitos
3. **Use regularmente**: Melhores resultados com uso consistente
4. **Salve análises**: Revise decisões passadas

## 🎯 Casos de Uso Principais

### Para Iniciantes
- Use o Chat para tirar dúvidas
- Leia a aba Educação
- Comece com perfil Conservador
- Faça análises semanais

### Para Investidores Ativos
- Análises de carteira quinzenais
- Relatórios mensais
- Simulação de cenários
- Comparação com benchmarks

### Para Estudantes
- Aprenda conceitos na aba Educação
- Teste diferentes estratégias
- Simule cenários diversos
- Compare perfis de risco

---

**Dica Final**: O sistema aprende com seu uso. Quanto mais você usar e adicionar contexto (carteira, perfil), melhores serão as análises!

🎉 **Boa sorte com seus investimentos!**
