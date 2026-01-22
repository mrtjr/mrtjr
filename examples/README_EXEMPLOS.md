# 📁 Exemplos de Uso

Esta pasta contém arquivos de exemplo para testar o sistema.

## Portfolio de Exemplo

**Arquivo**: `portfolio_exemplo.json`

Carteira diversificada exemplo com:
- 3 ações (Petrobras, Itaú, Vale)
- 2 FIIs (HASH11, KNRI11)
- 2 renda fixa (Tesouro Selic, CDB)
- 1 cripto (Bitcoin)

### Como Usar

1. **Copiar para o sistema**:
   ```bash
   cp examples/portfolio_exemplo.json data/portfolio.json
   ```

2. **Importar manualmente**:
   - Abra o arquivo `portfolio_exemplo.json`
   - Adicione cada ativo manualmente na aba Carteira
   - Ou edite `data/portfolio.json` diretamente

3. **Testar análise**:
   - Vá na aba Carteira
   - Clique em "Analisar Carteira Completa"
   - Veja os 7 agentes trabalhando

## Composição do Portfólio Exemplo

### Valor Total: ~R$ 143.000

**Alocação por Classe:**
- Renda Fixa: ~44% (R$ 62.500)
- Ações: ~41% (R$ 59.050)
- FIIs: ~10% (R$ 12.590)
- Criptomoedas: ~5% (R$ 17.500)

**Perfil**: Moderado
**Score de Risco Esperado**: ~5-6/10

## Perguntas para Testar no Chat

Depois de carregar a carteira, teste estas perguntas:

```
1. "Analise minha carteira e diga se está bem diversificada"

2. "Qual ação tem melhor potencial de valorização?"

3. "Devo aumentar minha exposição a FIIs?"

4. "Como está o cenário macroeconômico para renda fixa?"

5. "Minha carteira está adequada para perfil moderado?"
```

## Cenários para Testar

**Cenário Otimista:**
- Selic: 9%
- Dólar: R$ 4.50
- IPCA: 3.5%

**Cenário Neutro:**
- Selic: 11.75%
- Dólar: R$ 5.00
- IPCA: 4.5%

**Cenário Pessimista (Stress Test):**
- Selic: 15%
- Dólar: R$ 6.50
- IPCA: 8%

## Relatórios Recomendados

1. **Relatório de Mercado Atual**
   - Panorama geral
   - Útil para decisões estratégicas

2. **Análise Macroeconômica**
   - Contexto profundo
   - Entenda o cenário

3. **Recomendações por Perfil**
   - Personalizadas para você
   - Ações concretas

---

**Dica**: Use este portfólio exemplo para aprender o sistema antes de adicionar seus dados reais!
