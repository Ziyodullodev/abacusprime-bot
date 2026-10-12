import { useMemo, useState } from "react";
import { GameProps, useTimer } from "./engine";
import { formatTime } from "../components/ui";
import { gridSize, range, shuffle } from "./common";
import { haptic } from "../lib/telegram";

// Shulte jadvali: 1..N raqamlarini tartib bilan topish. Reyting — vaqt (+ xato jarimasi).
export function Schulte({ variant, onFinish }: GameProps) {
  const n = gridSize(variant);
  const cells = useMemo(() => shuffle(range(n * n)), [n]);
  const [next, setNext] = useState(1);
  const [mistakes, setMistakes] = useState(0);
  const [wrong, setWrong] = useState<number | null>(null);
  const running = next <= n * n;
  const ms = useTimer(running);

  function tap(value: number) {
    if (!running) return;
    if (value === next) {
      haptic("light");
      if (next === n * n) { onFinish({ score: 0, time_ms: Math.round(ms), mistakes }); }
      setNext((v) => v + 1);
    } else {
      haptic("error");
      setMistakes((m) => m + 1);
      setWrong(value);
      setTimeout(() => setWrong((w) => (w === value ? null : w)), 250);
    }
  }

  return (
    <div>
      <div className="row" style={{ justifyContent: "space-between", marginBottom: 14 }}>
        <Badge>Keyingi: <b>{Math.min(next, n * n)}</b></Badge>
        <Badge>⏱ {formatTime(ms)}</Badge>
        <Badge>❌ {mistakes}</Badge>
      </div>
      <div style={{ display: "grid", gridTemplateColumns: `repeat(${n}, 1fr)`, gap: 6 }}>
        {cells.map((v) => {
          const done = v < next;
          return (
            <button key={v} onClick={() => tap(v)} style={{
              aspectRatio: "1", borderRadius: 12, fontWeight: 900,
              fontSize: n <= 3 ? 30 : n === 4 ? 24 : 19,
              color: done ? "#bdbad0" : "var(--ink)",
              background: wrong === v ? "#f3b4b4" : done ? "#f0eefb" : "#fff",
              boxShadow: done ? "none" : "0 3px 8px rgba(113,97,204,0.12)",
              transition: "background .15s",
            }}>{v}</button>
          );
        })}
      </div>
    </div>
  );
}

function Badge({ children }: { children: React.ReactNode }) {
  return <div className="card" style={{ padding: "8px 14px", fontWeight: 800, color: "var(--purple-bright)" }}>{children}</div>;
}
