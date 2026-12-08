# 🤖 Robô de Contratos Públicos: Portal da Transparência

Automação em **Python** que coleta contratos do Governo Federal pela **API oficial do Portal da Transparência**, trata os dados e entrega uma **planilha Excel pronta para análise financeira**, com indicadores, resumos, gráficos e **alertas automáticos** de contratos que merecem atenção.

> **Problema de negócio:** um analista que precisa acompanhar os contratos de um órgão teria que consultar o portal manualmente, copiar os dados página por página, montar a planilha, formatar e procurar inconsistências. O robô faz tudo isso em segundos e sem erro de digitação.

---

## 🔄 Fluxo do robô

```mermaid
flowchart LR
    A[Parâmetros<br/>órgão + período] --> B[Coleta na API<br/>paginação + novas tentativas]
    B --> C[(JSON bruto<br/>saida/)]
    C --> D[Tratamento<br/>pandas]
    D --> E[Regras de negócio<br/>alertas]
    E --> F[📊 Planilha Excel<br/>formatada + gráficos]
    B -. log .-> L[logs/]
    D -. log .-> L
```

## 📊 O que a planilha entrega

| Aba | Conteúdo |
|---|---|
| **Painel** | Quantidade de contratos e fornecedores, valor total, médio, mediano e maior contrato |
| **Contratos** | Todos os contratos tratados: fornecedor, CNPJ, objeto, modalidade, vigência, valor inicial/final, variação em R$ e % |
| **Por fornecedor** | Ranking por valor recebido e % do total, com gráfico dos 10 maiores |
| **Por mês** | Evolução mensal do valor contratado, com gráfico |
| **Por modalidade** | Pregão, dispensa, inexigibilidade etc. |
| **Alertas** | Contratos que caíram em alguma regra de atenção (abaixo) |
| **Sobre** | Fonte, parâmetros e data da coleta (rastreabilidade) |

### 🚨 Regras de alerta

| Alerta | Regra |
|---|---|
| Acréscimo acima de 25% | Valor final ficou mais de 25% acima do inicial (referência: Lei 14.133/2021, art. 125) |
| Valor fora do padrão | Contrato acima do percentil 95 de valor do período |
| Concentração em um fornecedor | Um único fornecedor recebeu mais de 30% do valor total |
| Valor ausente ou zerado | Contrato sem valor informado |
| Vigência inconsistente | Data de fim anterior à data de início |

> ⚠️ Alertas são **pontos de atenção para análise humana**, não indicam irregularidade.

## 🧱 Boas práticas de RPA aplicadas

Mesmo sendo em Python, o robô segue os conceitos do **REFramework (UiPath)**:

- **Business Exception x System Exception:** erro de dados/parâmetros (chave inválida, período invertido) não é repetido; falha técnica (API fora do ar, limite de requisições `429`, erro `5xx`) tem **novas tentativas com espera crescente**.
- **Logs** de cada execução no terminal e em arquivo (`logs/`).
- **Dado bruto salvo** antes do tratamento: dá para reprocessar sem chamar a API de novo.
- **Configuração fora do código** (`.env`) e **nenhuma credencial no repositório**.
- **Códigos de saída** (`0` sucesso, `2` erro de negócio, `3` erro de sistema), prontos para um orquestrador ou agendador.
- **Testes automatizados** (`pytest`), inclusive simulando falhas da API.

## ▶️ Como rodar

**1. Instalar** (Python 3.10+):

```powershell
git clone https://github.com/LorranBRS/meu-projeto-para-rpa.git
cd meu-projeto-para-rpa
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

**2. Testar sem chave** (dados fictícios):

```powershell
python main.py --exemplo
```

**3. Usar dados reais:**

1. Pegue sua chave gratuita em <https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email>
2. Copie `.env.example` para `.env` e coloque a chave em `PORTAL_TRANSPARENCIA_CHAVE`
3. Descubra o código do órgão e rode:

```powershell
python main.py --buscar-orgao "educação"
python main.py --orgao 26000 --inicio 01/01/2026 --fim 31/03/2026
```

A planilha é salva em `saida/`.

**Rodar os testes:**

```powershell
pytest
```

## 📁 Estrutura

```
├── main.py                  # ponto de entrada (linha de comando)
├── robo/
│   ├── cliente_api.py       # chamadas à API, paginação e novas tentativas
│   ├── tratamento.py        # limpeza, cálculos, resumos e regras de alerta
│   ├── planilha.py          # geração e formatação do Excel + gráficos
│   ├── excecoes.py          # BusinessException / SystemException
│   ├── config.py            # leitura do .env
│   └── logs.py              # log em tela e arquivo
├── dados/exemplo/           # dados FICTÍCIOS para demonstração
└── tests/                   # testes automatizados
```

## 🛠️ Tecnologias

Python · Requests · pandas · openpyxl · pytest · API REST

## 🗺️ Próximos passos

- [ ] **IA:** classificar automaticamente o *objeto* dos contratos (TI, obras, limpeza, saúde...) e gerar um resumo em texto
- [ ] Consultar o CNPJ dos fornecedores (BrasilAPI) para checar data de abertura e situação cadastral
- [ ] Enviar a planilha por e-mail automaticamente
- [ ] Agendar a execução (GitHub Actions / Agendador de Tarefas)
- [ ] Versão do mesmo fluxo em **UiPath** e **Power Automate Desktop**

Plano detalhado em [docs/CONTINUAR_DAQUI.md](docs/CONTINUAR_DAQUI.md) e nas [issues do projeto](https://github.com/LorranBRS/meu-projeto-para-rpa/issues).

---

Dados: [Portal da Transparência - CGU](https://portaldatransparencia.gov.br/), dados públicos do Governo Federal.
