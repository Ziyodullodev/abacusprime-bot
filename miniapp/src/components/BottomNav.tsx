import { NavLink } from "react-router-dom";
import { haptic } from "../lib/telegram";

const items = [
  { to: "/", icon: "🎮", label: "O'yinlar" },
  { to: "/rating", icon: "🏆", label: "Reyting" },
  { to: "/competition", icon: "🥇", label: "Musobaqa" },
  { to: "/profile", icon: "👤", label: "Profil" },
];

export function BottomNav() {
  return (
    <nav style={{
      position: "fixed", bottom: 0, left: 0, right: 0, maxWidth: 480, margin: "0 auto",
      background: "var(--purple-soft)", borderRadius: "22px 22px 0 0",
      display: "flex", padding: `10px 8px calc(10px + env(safe-area-inset-bottom))`,
      boxShadow: "0 -4px 16px rgba(113,97,204,0.2)", zIndex: 30,
    }}>
      {items.map((it) => (
        <NavLink key={it.to} to={it.to} onClick={() => haptic()} end={it.to === "/"} style={({ isActive }) => ({
          flex: 1, textAlign: "center", color: "#fff", fontWeight: 800, fontSize: 11,
          opacity: isActive ? 1 : 0.65,
        })}>
          {({ isActive }) => (
            <div style={{ transform: isActive ? "translateY(-2px)" : "none", transition: "transform .15s" }}>
              <div style={{ fontSize: 22 }}>{it.icon}</div>
              {it.label}
            </div>
          )}
        </NavLink>
      ))}
    </nav>
  );
}
