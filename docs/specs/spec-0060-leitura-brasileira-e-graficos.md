# Spec 0060 — Leitura de CSV Brasileiro e Gráficos de Relação

| Item | Descrição |
|------|-----------|
| **ID** | Spec 0060 |
| **Prioridade** | P1 |
| **Status** | Implementada — testes validados localmente |
| **Data** | 26/11/2026 |

---

## 1. Leitura de dados

| Caso | Regra |
|------|-------|
| Separador do CSV | `;`, tabulação, `|` ou `,`, detectado pelo cabeçalho e pelas linhas |
| Vírgula decimal | Em arquivos com `;`, colunas como `1.234,56` viram números |
| Ponto de milhar | Só vale quando o arquivo já mostrou vírgula decimal |
| Datas | `25/12/2025` e `25-12-2025` são reconhecidas como data |
| Booleanos | Filtro aceita verdadeiro/falso, true/false, sim/não e 1/0 |

## 2. Gráficos

| Gráfico | Regra |
|---------|-------|
| Boxplot | Colunas numéricas contínuas; atípicos além de 1,5 × intervalo interquartil |
| Correlação | Pearson entre até 12 colunas numéricas |
| Dispersão | Eixos à escolha; amostra de até 500 linhas |

Os gráficos são SVG/CSS, sem biblioteca nova, e todos têm os números em tabela.
A correlação usa todas as linhas, mesmo quando a dispersão mostra uma amostra.
