# 📌 Continuar daqui

Guia para retomar o projeto em outro computador: o que já está pronto, como configurar e o plano dos próximos passos.

## ✅ Estado atual (08/12/2026)

- [x] Coleta de contratos pela API do Portal da Transparência (paginação + novas tentativas)
- [x] Tratamento com pandas (datas, valores, duplicados, variação, duração)
- [x] Planilha Excel formatada: Painel, Contratos, Por fornecedor, Por mês, Por modalidade, Alertas, Sobre
- [x] Regras de alerta (acréscimo > 25%, valor fora do padrão, concentração, valor zerado, vigência inconsistente)
- [x] Modo exemplo com dados fictícios (`python main.py --exemplo`)
- [x] 12 testes automatizados passando
- [ ] **Ainda não testado com dados reais:** falta a chave da API

## 🖥️ Configurar no PC principal

```powershell
git clone https://github.com/LorranBRS/meu-projeto-para-rpa.git
cd meu-projeto-para-rpa
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pytest
python main.py --exemplo
```

Depois:

1. Pegar a chave gratuita: <https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email>
2. Copiar `.env.example` para `.env` e colocar a chave em `PORTAL_TRANSPARENCIA_CHAVE`
3. Primeiro teste real:
   ```powershell
   python main.py --buscar-orgao "educação"
   python main.py --orgao 26000 --inicio 01/01/2026 --fim 31/01/2026
   ```
4. Conferir se os nomes dos campos da resposta real batem com o que o código espera (`robo/tratamento.py`, função `contratos_para_tabela`). O código foi escrito pela documentação oficial (Swagger), sem acesso à API real.
5. Tirar um **print da planilha** e colocar no README (pasta `docs/img/`).

> ⚠️ O `.env` nunca vai para o GitHub (já está no `.gitignore`). Não cole a chave em nenhum outro arquivo.

## 🗺️ Próximos passos (em ordem)

Cada item também está aberto como *issue* no GitHub.

### 1. Testar com dados reais
Ver a seção acima. Ajustar o tratamento se algum campo vier diferente.

### 2. IA: classificar o objeto dos contratos e gerar resumo
- Criar `robo/ia.py`.
- Para cada contrato, mandar o texto do **objeto** para um modelo de IA e pedir uma categoria fixa: TI, Obras, Limpeza/Conservação, Vigilância, Saúde, Transporte, Material de consumo, Consultoria, Outros.
- Nova coluna **"Categoria (IA)"** e nova aba **"Por categoria"**.
- Gerar um **resumo em texto** do período (3 a 5 parágrafos) a partir dos indicadores e dos alertas, e colocá-lo na aba Painel.
- Opções de IA:
  - **Ollama** (modelo local, grátis, roda no PC)
  - **API paga com modelo barato** (ex.: Claude Haiku), processando em lote para custar centavos
- Boas práticas: chave da IA também no `.env`; guardar a classificação em cache (JSON) para não pagar duas vezes pelo mesmo contrato; ter um modo sem IA (`--sem-ia`).
- No README, deixar claro que a classificação é automática e pode errar.

### 3. Enriquecer fornecedores com CNPJ (BrasilAPI)
- `https://brasilapi.com.br/api/cnpj/v1/{cnpj}` (sem chave)
- Trazer data de abertura, situação cadastral, porte e atividade principal (CNAE).
- Novo alerta: **empresa aberta há menos de 1 ano** com contrato alto, ou **situação diferente de ATIVA**.
- Cuidado: só para CNPJ (pessoa jurídica); respeitar limite de requisições (pausa entre chamadas + cache).

### 4. Enviar a planilha por e-mail
- `smtplib` com uma conta de teste; usuário e senha de app no `.env`.
- Corpo do e-mail com o resumo (indicadores + quantidade de alertas) e a planilha anexada.

### 5. Agendar a execução
- Opção local: **Agendador de Tarefas do Windows** rodando um `.bat`.
- Opção nuvem: **GitHub Actions** com `schedule` (cron) e a chave guardada em *Secrets* do repositório.

### 6. Versão em UiPath e Power Automate Desktop
- Mesmo fluxo: *HTTP Request* na API → *Deserialize JSON* → *Build Data Table* → *Write Range* no Excel.
- No UiPath, usar o **REFramework** (cada página da API pode ser uma transação).
- Salvar o projeto em `uipath/` e `power-automate/` neste repositório, com prints/vídeo no README.
- Mostra para o recrutador que você domina as duas formas de automatizar (código e RPA low-code).

## 💡 Outras ideias de projeto para o portfólio

1. **RPA Challenge com UiPath + REFramework** (rpachallenge.com): o clássico que recrutador de RPA reconhece.
2. **Processamento de notas/boletos:** ler e-mails, baixar PDFs, extrair dados (pdfplumber ou IA), validar e gravar no banco. Versões em Python e Power Automate.
3. **Painel de monitoramento de robôs:** API FastAPI recebendo logs dos robôs + SQL + dashboard Streamlit (taxa de sucesso, erros mais comuns, alertas). Bom para vagas de **Suporte/Sustentação RPA**.
4. **Agente de IA / RAG:** responder perguntas sobre documentos (PDFs) ou executar tarefas a partir de um pedido em texto (tool calling), exposto via API REST.
5. **Web scraping com Playwright + agendamento** em books.toscrape.com, salvando em banco e gerando planilha diária via GitHub Actions.

Outras APIs públicas úteis: Câmara dos Deputados (gastos da cota parlamentar), Querido Diário (diários oficiais municipais), IBGE, Banco Central (dólar, Selic, IPCA), BrasilAPI.

## 🎯 Dicas de apresentação

- README com problema de negócio, GIF/print do robô rodando e como rodar.
- Commits pequenos e frequentes, com mensagens claras.
- Fixar os melhores repositórios no perfil e colocar o link do GitHub no LinkedIn.
- Certificação gratuita **UiPath RPA Associate** (UiPath Academy): pedida em várias vagas júnior.
