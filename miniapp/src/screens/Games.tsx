import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, GameInfo } from "../lib/api";
import { Loader, ErrorBox } from "../components/ui";
import { ChildBadge } from "../components/ChildBadge";
import { GAME_IMAGES } from "../games/images";
import { haptic } from "../lib/telegram";

// Hozircha faqat "Diqqat" bo'limi. Keyin boshqa bo'limlar qo'shiladi.
export function Games() {
  const [games, setGames] = useState<GameInfo[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const nav = useNavigate();

  useEffect(() => {
    api.catalog().then((d) => setGames(d.games)).catch((e) => setError(e.message));
  }, []);

  if (error) return <div className="screen"><ErrorBox message={error} onRetry={() => location.reload()} /></div>;
  if (!games) return <Loader />;
  const attention = games.filter((g) => g.category === "attention");

  return (
    <div className="screen">
      <div className="row" style={{ marginBottom: 18 }}>
        <h1 className="title h1" style={{ margin: 0 }}>Diqqat</h1>
        <div className="spacer" />
        <ChildBadge />
      </div>
      <div className="grid">
        {attention.map((g) => (
          <button key={g.slug} onClick={() => { haptic(); nav(`/game/${g.slug}`); }} style={{
            background: "linear-gradient(150deg, var(--cat-attention-1), var(--cat-attention-2))",
            borderRadius: "var(--radius)", padding: "18px 14px", minHeight: 150, textAlign: "left",
            color: "#fff", boxShadow: "0 6px 16px var(--green-shadow)", display: "flex", flexDirection: "column",
          }}>
            <div style={{ fontWeight: 900, fontSize: 15, lineHeight: 1.2, textShadow: "0 1px 2px rgba(0,0,0,0.1)" }}>
              {g.title.toUpperCase()}
            </div>
            <div className="spacer" />
            <div style={{ alignSelf: "center", marginTop: 8 }}>
              <img src={GAME_IMAGES[g.slug]} alt="" style={{ width: 92, height: 92, objectFit: "contain",
                filter: "drop-shadow(0 4px 6px rgba(0,0,0,0.12))" }} />
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}
