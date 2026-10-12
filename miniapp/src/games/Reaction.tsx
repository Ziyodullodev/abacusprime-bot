import { useEffect, useRef, useState } from "react";
import { GameProps } from "./engine";
import { haptic } from "../lib/telegram";

// Reaksiya: belgilangan vaqt ichida yonayotgan katakni imkon qadar ko'p bosish. Reyting — ball (urishlar soni).
const GRID = 3;

export function Reaction({ variant, onFinish }: GameProps) {
  const seconds = Number(variant) || 15;
  const [left, setLeft] = useState(seconds);
  const [active, setActive] = useState(() => rnd());
  const [score, setScore] = useState(0);
  const [miss, setMiss] = useState(0);
  const finished = useRef(false);

  useEffect(() => {
    const id = setInterval(() => {
      setLeft((t) => {
        if (t <= 1) {
          clearInterval(id);
          if (!finished.current) {
            finished.current = true;
            setScore((s) => { onFinish({ score: s, time_ms: seconds * 1000, mistakes: miss }); return s; });
          }
          return 0;
        }
        return t - 1;
      });
    }, 1000);
    return () => clearInterval(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function tap(i: number) {
    if (finished.current) return;
    if (i === active) { haptic("light"); setScore((s) => s + 1); setActive(rnd(active)); }
    else { haptic("error"); setMiss((m) => m + 1); }
  }

  return (
    <div>
      <div className="row" style={{ justifyContent: "space-between", marginBottom: 18 }}>
        <div className="card" style={{ padding: "8px 16px", fontWeight: 900, color: "var(--green-2)", fontSize: 22 }}>{score}</div>
        <div className="card" style={{ padding: "8px 16px", fontWeight: 900, color: "var(--orange-deep)", fontSize: 22 }}>⏱ {left}</div>
      </div>
      <div style={{ display: "grid", gridTemplateColumns: `repeat(${GRID}, 1fr)`, gap: 10 }}>
        {Array.from({ length: GRID * GRID }, (_, i) => (
          <button key={i} onClick={() => tap(i)} style={{
            aspectRatio: "1", borderRadius: 18,
            background: i === active ? "linear-gradient(180deg,var(--green-1),var(--green-2))" : "#eceafb",
            boxShadow: i === active ? "0 6px 14px var(--green-shadow)" : "inset 0 2px 6px rgba(113,97,204,0.08)",
            transition: "background .08s",
          }} />
        ))}
      </div>
    </div>
  );
}

function rnd(not?: number): number {
  let v = Math.floor(Math.random() * GRID * GRID);
  while (v === not) v = Math.floor(Math.random() * GRID * GRID);
  return v;
}
