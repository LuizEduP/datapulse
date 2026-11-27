import { useState } from "react";
import { PublicUser } from "../lib/datasets";

/** Foto da conta Google, ou a inicial do nome quando não houver. */
export default function Avatar({ user }: { user: Pick<PublicUser, "name" | "picture"> }) {
  // Se a foto não carregar, mostra a inicial em vez de uma imagem quebrada.
  const [failed, setFailed] = useState<string | null>(null);
  if (user.picture && user.picture !== failed) {
    return (
      <img
        className="avatar"
        src={user.picture}
        alt=""
        referrerPolicy="no-referrer"
        onError={() => setFailed(user.picture)}
      />
    );
  }
  return (
    <span className="avatar" aria-hidden="true">
      {user.name.charAt(0).toUpperCase()}
    </span>
  );
}
