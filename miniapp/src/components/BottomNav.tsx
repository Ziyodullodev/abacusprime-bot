import { NavLink, useNavigate, useLocation } from "react-router-dom";
import { haptic } from "../lib/telegram";
import { GamesIcon, TrophyIcon, MedalIcon, FriendsIcon, ProfileIcon } from "./icons";

const BAR = 64;   // panel balandligi
const FAB = 60;   // markaziy tugma diametri
const CRADLE = 78; // o'yiq (botiq) diametri

const sideItems = [
  { to: "/rating", label: "Reyting", Icon: TrophyIcon },
  { to: "/competition", label: "Musobaqa", Icon: MedalIcon },
  { to: "/friends", label: "Do'stlar", Icon: FriendsIcon },
  { to: "/profile", label: "Profil", Icon: ProfileIcon },
];

function Item({ to, Icon }: { to: string; Icon: typeof TrophyIcon }) {
  return (
    <NavLink to={to} onClick={() => haptic()} style={({ isActive }) => ({
      flex: 1, display: "grid", placeItems: "center", color: "#fff",
      opacity: isActive ? 1 : 0.6, transition: "opacity .15s, transform .15s",
      transform: isActive ? "translateY(-2px)" : "none",
    })}>
      <Icon />
    </NavLink>
  );
}

export function BottomNav() {
  const nav = useNavigate();
  const loc = useLocation();
  const homeActive = loc.pathname === "/";

  return (
    <nav style={{
      position: "fixed", bottom: 0, left: 0, right: 0, maxWidth: 480, margin: "0 auto",
      height: `calc(${BAR}px + env(safe-area-inset-bottom))`, zIndex: 30,
    }}>
      {/* Panel */}
      <div style={{
        position: "absolute", left: 0, right: 0, bottom: 0, height: `calc(${BAR}px + env(safe-area-inset-bottom))`,
        background: "var(--purple-soft)", borderRadius: "26px 26px 0 0",
        boxShadow: "0 -6px 20px rgba(113,97,204,0.28)",
        display: "flex", alignItems: "flex-start", paddingTop: 12,
      }}>
        <div style={{ display: "flex", flex: 1 }}>
          <Item {...sideItems[0]} />
          <Item {...sideItems[1]} />
        </div>
        <div style={{ width: CRADLE }} /> {/* FAB uchun joy */}
        <div style={{ display: "flex", flex: 1 }}>
          <Item {...sideItems[2]} />
          <Item {...sideItems[3]} />
        </div>
      </div>

      {/* O'yiq (botiq) — sahifa foni rangidagi doira */}
      <div style={{
        position: "absolute", left: "50%", top: -CRADLE / 2 + 6, transform: "translateX(-50%)",
        width: CRADLE, height: CRADLE, borderRadius: "50%", background: "var(--bg)",
      }} />

      {/* Markaziy FAB — O'yinlar (uy) */}
      <button onClick={() => { haptic("medium"); nav("/"); }} aria-label="O'yinlar" style={{
        position: "absolute", left: "50%", top: -FAB / 2 + 2, transform: "translateX(-50%)",
        width: FAB, height: FAB, borderRadius: "50%",
        background: "linear-gradient(180deg, var(--fab) 0%, var(--fab-shadow) 100%)",
        color: "#fff", display: "grid", placeItems: "center",
        boxShadow: homeActive ? "0 8px 20px rgba(254,155,75,0.6)" : "0 6px 14px rgba(236,135,55,0.45)",
        border: "4px solid var(--bg)", transition: "box-shadow .2s, transform .1s",
      }}
        onPointerDown={(e) => (e.currentTarget.style.transform = "translateX(-50%) scale(0.94)")}
        onPointerUp={(e) => (e.currentTarget.style.transform = "translateX(-50%)")}
      >
        <GamesIcon size={28} />
      </button>
    </nav>
  );
}
