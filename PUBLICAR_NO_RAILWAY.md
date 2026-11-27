# Como publicar no Railway

O `Dockerfile` da raiz já compila o site, instala a API, aplica as migrações e
sobe tudo num só serviço. O banco é um PostgreSQL do próprio Railway.

## 1. Antes

- [ ] Conferir que `pytest -q` (em `backend`) e `npm run build` (em `frontend`)
      passam, como no [README](README.md#testes-e-build).
- [ ] Ter conta no [GitHub](https://github.com/) e no [Railway](https://railway.com/).

## 2. Enviar para o GitHub

**Não arraste a pasta para o site do GitHub:** isso pode enviar o `.env` (seus
segredos) e o banco com os seus dados. Use o
[GitHub Desktop](https://desktop.github.com/), que respeita o `.gitignore`:

- [ ] **File > Add local repository**, escolher a pasta do projeto e aceitar
      criar o repositório (deixe "Git ignore" em **None**: o arquivo já existe).
- [ ] Antes do commit, conferir a lista: **não** podem aparecer `.env`, `.db`,
      `.venv`, `node_modules` nem arquivos `.log`.
- [ ] Fazer o commit e clicar em **Publish repository**.

## 3. Criar o projeto no Railway

- [ ] **New Project > Deploy from GitHub repo** e escolher o repositório.
- [ ] No mesmo projeto, criar um serviço **Database > PostgreSQL**.

## 4. Variáveis do serviço do DataPulse (aba Variables)

| Nome | Valor |
|------|-------|
| `DATABASE_URL` | `${{Postgres.DATABASE_URL}}` |
| `GOOGLE_CLIENT_ID` | o mesmo ID que está em `backend/.env` |
| `JWT_SECRET_KEY` | um segredo **novo** (comando abaixo) |
| `ALLOWED_EMAILS` | quem pode entrar, separado por vírgula |

- `Postgres` é o nome do serviço do banco; se o seu tiver outro nome, troque.
- Para gerar o segredo, no Prompt de Comando:
  `py -c "import secrets; print(secrets.token_urlsafe(48))"`
- `ALLOWED_EMAILS` aceita e-mails e domínios, por exemplo
  `ana@gmail.com,@escola.br`. **Vazio = qualquer conta Google entra.** Inclua o
  e-mail do professor se ele for testar.
- Depois de salvar, aplique as mudanças para o Railway publicar de novo.

## 5. Endereço e Google

- [ ] No serviço: **Settings > Networking > Generate Domain**.
- [ ] No [Google Cloud Console](https://console.cloud.google.com/), em
      **Clientes**, abrir o seu cliente e adicionar o endereço
      `https://...` gerado em **Origens JavaScript autorizadas** (sem `/` no fim).
- [ ] Opcional: **Settings > Deploy > Healthcheck Path** = `/health`.

## 6. Conferir

- [ ] Abrir `https://SEU-ENDERECO/health`: deve mostrar `"database":"ok"`.
- [ ] Entrar com o Google, enviar uma base e comentar.
- [ ] Publicar de novo (um commit qualquer) e ver se a base continua lá.

## Bom saber

- O site publicado **começa vazio**: o `dev.db` do seu computador não vai junto.
- Cada commit enviado ao GitHub gera uma nova publicação.
- Se o deploy falhar, abra os logs no Railway. A mensagem
  `Defina a variavel DATABASE_URL` indica que a variável está faltando.
- Custo (consultado em 27/11/2026): teste com US$ 5 de crédito por 30 dias;
  plano Hobby de US$ 5 por mês com US$ 5 de uso incluído. Confira em
  <https://railway.com/pricing>.
