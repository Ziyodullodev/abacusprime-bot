import { HashRouter, Route, Routes, useLocation } from "react-router-dom";
import { StoreProvider } from "./lib/store";
import { BottomNav } from "./components/BottomNav";
import { Games } from "./screens/Games";
import { Game } from "./screens/Game";
import { Rating } from "./screens/Rating";
import { Competition } from "./screens/Competition";
import { Profile } from "./screens/Profile";
import { Friends } from "./screens/Friends";

function Shell() {
  const loc = useLocation();
  const inGame = loc.pathname.startsWith("/game/");
  return (
    <div className="app">
      <Routes>
        <Route path="/" element={<Games />} />
        <Route path="/game/:slug" element={<Game />} />
        <Route path="/rating" element={<Rating />} />
        <Route path="/competition" element={<Competition />} />
        <Route path="/friends" element={<Friends />} />
        <Route path="/profile" element={<Profile />} />
      </Routes>
      {!inGame && <BottomNav />}
    </div>
  );
}

export default function App() {
  return (
    <StoreProvider>
      <HashRouter>
        <Shell />
      </HashRouter>
    </StoreProvider>
  );
}
