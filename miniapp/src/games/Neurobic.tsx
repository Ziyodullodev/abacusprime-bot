import { useEffect, useRef, useState } from "react";
import { GameProps } from "./engine";
import { haptic } from "../lib/telegram";

// Neyrobika (mashq): ekranda ketma-ket shakllar chiqadi, bola ularni ko'rib takrorlaydi.
// Reyting yo'q — faqat diqqatni jamlash mashqi. 10 ta ko'rsatiladi.
const SHAPES = ["🔺", "🔵", "🟩", "⭐", "🔶", "❤️"];
const COUNT = 10;
const INTERVAL = 1500;

export function Neurobic({ onFinish }: GameProps) {
  const [idx, setIdx] = useState(0);
  const [shape, setShape] = useState(SHAPES[0]);
  const start = useRef(performance.now());

  useEffect(() => {
    if (idx >= COUNT) { onFinish({ score: 0, time_ms: Math.round(performance.now() - start.current), mistakes: 0 }); return; }
    setShape(SHAPES[Math.floor(Math.random() * SHAPES.length)]);
    haptic("light");
    const id = setTimeout(() => setIdx((i) => i + 1), INTERVAL);
    return () => clearTimeout(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [idx]);

  return (
    <div style={{ textAlign: "center" }}>
      <div className="card" style={{ padding: "10px 16px", display: "inline-block", fontWeight: 800, color: "var(--purple-bright)" }}>
        {Math.min(idx + 1, COUNT)} / {COUNT}
      </div>
      <div style={{ display: "grid", placeItems: "center", height: "55vh", fontSize: 120 }} key={idx}>
        <span style={{ animation: "pop .4s ease" }}>{shape}</span>
      </div>
      <p className="muted" style={{ fontWeight: 700 }}>Shaklni ko'ring va eslang</p>
      <style>{`@keyframes pop{from{transform:scale(.3);opacity:0}to{transform:scale(1);opacity:1}}`}</style>
    </div>
  );
}
