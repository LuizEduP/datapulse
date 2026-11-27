# Spec 0059 — Login com Google e Compartilhamento de Bases

| Item | Descrição |
|------|-----------|
| **ID** | Spec 0059 |
| **Prioridade** | P0 |
| **Status** | Implementada — migração e testes validados localmente |
| **Data** | 26/11/2026 |
| **Substitui** | Login por e-mail/senha (Spec 0004) e cadastro (Spec 0005) |

---

## 1. Objetivo

Cada pessoa entra com a própria conta Google, envia bases com uma análise
escrita, e todos os usuários logados podem pesquisar, abrir, comentar e baixar.

## 2. Regras

| Tema | Regra |
|------|-------|
| Login | Somente Google; sem senha |
| Sessão | JWT da API válido por 8 horas; sem refresh token |
| Visibilidade | Toda base enviada é visível para qualquer usuário logado |
| Download | Qualquer usuário logado pode consultar e exportar |
| Comentários | Qualquer usuário logado comenta; exclui o autor ou o dono da base |
| Edição e remoção | Somente o dono da base |
| Presets de exportação | Privados de cada usuário |
| Dados exibidos | Nome e foto; o e-mail não é mostrado a outros usuários |
| Exportação | Textos que seriam executados como fórmula saem como texto |
| Upload | A base só é salva se a análise funcionar |

## 3. Banco de dados (migração `0005`)

- `users`: ganha `google_sub`, `name`, `picture`; perde `hashed_password`.
- `datasets`: ganha `owner_id` e `description`.
- `export_presets`: ganha `user_id`.
- Nova tabela `dataset_comments`.

## 4. Fora do escopo

Bases privadas, moderação por administrador e recuperação de senha
(a Spec 0058 deixa de ser necessária sem senha própria).
