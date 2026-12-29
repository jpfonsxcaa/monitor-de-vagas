# Minha frente de vagas

## Colocar no ar (grátis)
1. Crie um repositório no GitHub e envie todo o conteúdo desta pasta (inclusive `.github`; use o GitHub Desktop).
2. Settings > Actions > General > Workflow permissions: "Read and write".
3. Settings > Pages: branch `main`, pasta `/docs`. O endereço do painel aparece ali.
4. Aba Actions > monitor > Run workflow. Depois roda sozinho 4 vezes por dia (o horário pode atrasar).

## Avisos (Settings > Secrets and variables > Actions)
- Telegram: fale com @BotFather, crie um bot e salve `TELEGRAM_TOKEN`. Envie "oi" ao bot, abra
  `https://api.telegram.org/bot<TOKEN>/getUpdates` e salve o número de `chat.id` em `TELEGRAM_CHAT_ID`.
- E-mail (opcional, Gmail): `EMAIL_USER` e `EMAIL_PASS` (senha de app).
- Adzuna (opcional): chaves gratuitas em developer.adzuna.com: `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`.

## Fontes
- Gupy: endereço usado pelo próprio portal, sem documentação oficial; pode mudar. O painel mostra se falhar.
- LinkedIn, Indeed, InfoJobs, Vagas.com e sites de empresas: **não são monitorados automaticamente**.
  Crie alertas neles e cadastre o que interessar em `docs/manual.json` (cole os requisitos em `descricao`).
- Nova fonte: escreva uma função em `monitor.py` e inclua em `FONTES`.

## Limites
A leitura dos requisitos usa regras de texto e pode errar: confira o anúncio. Distâncias são em linha reta.
No plano gratuito o painel é público; favoritos ficam só no seu navegador.
