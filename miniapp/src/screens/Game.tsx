import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api, GameInfo } from "../lib/api";
import { Loader, ErrorBox } from "../components/ui";
import { GameShell } from "../games/engine";
import { GAME_RENDERERS } from "../games";
import { useBackButton } from "../lib/telegram";

export function Game() {
  const { slug = "" } = useParams();
  const nav = useNavigate();
  const [games, setGames] = useState<GameInfo[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => { api.catalog().then((d) => setGames(d.games)).catch((e) => setError(e.message)); }, []);
  useBackButton(() => nav("/"), true);

  if (error) return <div className="screen"><ErrorBox message={error} onRetry={() => location.reload()} /></div>;
  if (!games) return <Loader />;
  const game = games.find((g) => g.slug === slug);
  const Render = GAME_RENDERERS[slug];
  if (!game || !Render) return <div className="screen"><ErrorBox message="O'yin topilmadi" onRetry={() => nav("/")} /></div>;

  return (
    <GameShell slug={game.slug} title={game.title} variants={game.variants} ranking={game.ranking} Render={Render} />
  );
}
