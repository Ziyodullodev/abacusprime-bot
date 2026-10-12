import { useEffect, useState } from "react";
import { api, GameInfo, LeaderRow } from "../lib/api";
import { Loader, ErrorBox, formatTime } from "../components/ui";

export function Rating() {
  const [games, setGames] = useState<GameInfo[]>([]);
  const [game, setGame] = useState<GameInfo | null>(null);
  const [variant, setVariant] = useState("");
  const [rows, setRows] = useState<LeaderRow[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.catalog().then((d) => {
      const ranked = d.games.filter((g) => g.ranking !== null);
      setGames(ranked);
      if (ranked[0]) { setGame(ranked[0]); setVariant(ranked[0].variants[0]); }
    }).catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    if (!game) return;
    setRows(null);
    api.leaderboard(game.slug, variant).then((d) => setRows(d.rows)).catch((e) => setError(e.message));
  }, [game, variant]);

  if (error) return <div className="screen"><ErrorBox message={error} /></div>;

  return (
    <div className="screen">
      <h1 className="title h1">Reyting 🏆</h1>
      <div className="row" style={{ flexWrap: "wrap", gap: 8, marginBottom: 10 }}>
        {games.map((g) => (
          <button key={g.slug} className="pill" onClick={() => { setGame(g); setVariant(g.variants[0]); }}
            style={{ background: game?.slug === g.slug ? "var(--purple-soft)" : "#e3dffb",
              color: game?.slug === g.slug ? "#fff" : "var(--purple-bright)", boxShadow: "none", padding: "8px 14px", fontSize: 13 }}>
            {g.title}
          </button>
        ))}
      </div>
      {game && game.variants.length > 1 && (
        <div className="row" style={{ flexWrap: "wrap", gap: 6, marginBottom: 14 }}>
          {game.variants.map((v) => (
            <button key={v} onClick={() => setVariant(v)} style={{
              padding: "6px 12px", borderRadius: 10, fontWeight: 800, fontSize: 13,
              background: v === variant ? "var(--green-2)" : "#efecfb", color: v === variant ? "#fff" : "var(--purple-bright)",
            }}>{v}</button>
          ))}
        </div>
      )}
      {!rows ? <Loader /> : rows.length === 0 ? (
        <div className="card" style={{ textAlign: "center" }}><p className="muted" style={{ fontWeight: 700 }}>Hali natijalar yo'q. Birinchi bo'ling!</p></div>
      ) : (
        <div className="card" style={{ padding: 6 }}>
          {rows.map((r) => (
            <div key={r.rank} className="row" style={{ padding: "11px 12px", borderBottom: "1px solid #f0eefb" }}>
              <div style={{ width: 30, fontWeight: 900, fontSize: 17,
                color: r.rank <= 3 ? "var(--orange-deep)" : "var(--ink-soft)" }}>
                {r.rank <= 3 ? ["🥇", "🥈", "🥉"][r.rank - 1] : r.rank}
              </div>
              <div style={{ fontWeight: 700, flex: 1 }}>{r.name}</div>
              <div style={{ fontWeight: 800, color: "var(--purple-bright)" }}>
                {game?.ranking === "time" ? formatTime(r.time_ms) : r.score}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
