import { useState } from "react";
import { useStore } from "../lib/store";
import { haptic } from "../lib/telegram";

// Natija kim nomidan yoziladi: tanlangan farzand yoki akkaunt egasi.
export function ChildBadge() {
  const { profile, activeChild, setActiveChild } = useStore();
  const [open, setOpen] = useState(false);
  if (!profile) return null;
  const label = activeChild ? activeChild.name : profile.name;

  return (
    <div style={{ position: "relative" }}>
      <button className="pill" style={{ background: "var(--purple-soft)", boxShadow: "4px 4px 0 0 var(--purple)" }}
        onClick={() => { setOpen((o) => !o); haptic(); }}>
        {activeChild ? "👶 " : "👤 "}{label} ▾
      </button>
      {open && (
        <div className="card" style={{ position: "absolute", right: 0, top: 50, zIndex: 20, width: 220, padding: 8 }}>
          <Option active={!activeChild} onClick={() => { setActiveChild(null); setOpen(false); }}>
            👤 {profile.name} (o'zim)
          </Option>
          {profile.children.map((c) => (
            <Option key={c.id} active={activeChild?.id === c.id} onClick={() => { setActiveChild(c); setOpen(false); }}>
              👶 {c.name} <span className="muted" style={{ fontSize: 12 }}>· {c.category}</span>
            </Option>
          ))}
          {profile.children.length === 0 && (
            <p className="muted" style={{ fontSize: 13, padding: 8, margin: 0 }}>
              Farzand qo'shish uchun botda kod kiriting.
            </p>
          )}
        </div>
      )}
    </div>
  );
}

function Option({ active, onClick, children }: { active: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button onClick={onClick} style={{
      display: "block", width: "100%", textAlign: "left", padding: "10px 12px", borderRadius: 10,
      background: active ? "#efecfb" : "transparent", color: "var(--ink)", fontWeight: 700, fontSize: 14,
    }}>{children}</button>
  );
}
