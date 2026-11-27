# Spec 0062 — Publicação no Railway

| Item | Descrição |
|------|-----------|
| **ID** | Spec 0062 |
| **Prioridade** | P1 |
| **Status** | Implementada — falta o primeiro deploy |
| **Data** | 27/11/2026 |

---

## 1. Objetivo

Publicar o DataPulse na internet como um só serviço, com banco PostgreSQL, e
poder limitar quem entra.

## 2. Regras

| Tema | Regra |
|------|-------|
| Serviço | `app.server` entrega o site compilado e a API em `/api` |
| Banco | PostgreSQL em produção; SQLite continua no desenvolvimento |
| Migrações | `alembic upgrade head` roda a cada início do contêiner |
| Configuração | Sem `DATABASE_URL`, o contêiner não sobe |
| Acesso | `ALLOWED_EMAILS` (e-mails ou `@domínio`); vazio libera todos |
| Sessão | Quem sai da lista recebe 401 no pedido seguinte |
| Textos | Nome de arquivo limitado a 255; caractere nulo é removido |

## 3. Fora do escopo

Backup do banco, domínio próprio e tela para administrar a lista de e-mails.
