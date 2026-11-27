import { FormEvent, useEffect, useState } from "react";
import { apiErrorMessage, apiFetch } from "../lib/api";
import { CommentOut } from "../lib/datasets";
import { formatDate } from "../lib/format";
import Avatar from "./Avatar";

type Props = {
  datasetId: number;
  /** Avisa o dashboard para atualizar a contagem nas listas. */
  onChange: () => void;
};

/** Comentários e análises dos usuários sobre uma base (Spec 0059). */
export default function Comments({ datasetId, onChange }: Props) {
  const [comments, setComments] = useState<CommentOut[] | null>(null);
  const [body, setBody] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    apiFetch(`/datasets/${datasetId}/comments`, { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error();
        setComments((await response.json()) as CommentOut[]);
      })
      .catch(() => {
        if (!controller.signal.aborted) setError("Não foi possível carregar os comentários.");
      });
    return () => controller.abort();
  }, [datasetId]);

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!body.trim()) return;
    setSending(true);
    setError(null);
    try {
      const response = await apiFetch(`/datasets/${datasetId}/comments`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ body }),
      });
      if (!response.ok) {
        setError(await apiErrorMessage(response, "Não foi possível comentar."));
        return;
      }
      const created = (await response.json()) as CommentOut;
      setComments((current) => [...(current ?? []), created]);
      setBody("");
      onChange();
    } catch {
      setError("Não foi possível conectar à API.");
    } finally {
      setSending(false);
    }
  }

  async function remove(commentId: number) {
    if (!window.confirm("Excluir este comentário?")) return;
    setError(null);
    try {
      const response = await apiFetch(`/datasets/${datasetId}/comments/${commentId}`, {
        method: "DELETE",
      });
      if (!response.ok) throw new Error();
      setComments((current) => (current ?? []).filter((item) => item.id !== commentId));
      onChange();
    } catch {
      setError("Não foi possível excluir o comentário.");
    }
  }

  return (
    <section className="panel">
      <h3>
        Comentários {comments && <span className="badge">{comments.length}</span>}
      </h3>
      {comments?.length === 0 && <p className="status">Ninguém comentou ainda.</p>}
      <ul className="comment-list">
        {comments?.map((comment) => (
          <li key={comment.id}>
            <Avatar user={comment.author} />
            <div>
              <p className="comment-meta">
                <strong>{comment.author.name}</strong> · {formatDate(comment.created_at)}
              </p>
              <p className="user-text">{comment.body}</p>
            </div>
            {comment.can_delete && (
              <button className="secondary" type="button" onClick={() => void remove(comment.id)}>
                Excluir
              </button>
            )}
          </li>
        ))}
      </ul>
      <form onSubmit={send}>
        <textarea
          aria-label="Novo comentário"
          placeholder="Escreva um comentário ou a sua análise"
          rows={3}
          maxLength={5000}
          value={body}
          onChange={(event) => setBody(event.target.value)}
        />
        <button className="secondary" type="submit" disabled={sending || !body.trim()}>
          {sending ? "Enviando..." : "Comentar"}
        </button>
      </form>
      {error && (
        <p className="api-error" role="alert">
          {error}
        </p>
      )}
    </section>
  );
}
