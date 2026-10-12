import { useMemo, useState } from "react";
import { GameProps, useTimer } from "./engine";
import { formatTime } from "../components/ui";
import { gridSize, shuffle } from "./common";
import { haptic } from "../lib/telegram";

// To'g'irlash sinovi: jadvaldagi BARCHA berilgan nishon harflarni topish.
// Ball = to'g'ri belgilangan / jami nishon * 100. Noto'g'ri bosish — xato.
const LETTERS = "абвгдежзиклмнопрстуфхцчшэюя".split("");

export function Proofreading({ variant, onFinish }: GameProps) {
  const n = gridSize(variant);
  const { grid, target, total } = useMemo(() => build(n), [n]);
  const [found, setFound] = useState<Set<number>>(new Set());
  const [mistakes, setMistakes] = useState(0);
  const [wrong, setWrong] = useState<number | null>(null);
  const done = found.size >= total;
  const ms = useTimer(!done);

  function tap(i: number) {
    if (done || found.has(i)) return;
    if (grid[i] === target) {
      haptic("light");
      const nf = new Set(found); nf.add(i); setFound(nf);
      if (nf.size >= total) {
        const score = Math.round((total / (total + mistakes)) * 100);
        onFinish({ score, time_ms: Math.round(ms), mistakes });
      }
    } else {
      haptic("error"); setMistakes((m) => m + 1); setWrong(i); setTimeout(() => setWrong((w) => (w === i ? null : w)), 220);
    }
  }

  return (
    <div>
      <div className="row" style={{ justifyContent: "space-between", marginBottom: 12 }}>
        <div className="card" style={{ padding: "8px 16px", fontWeight: 800 }}>
          Toping: <b style={{ color: "var(--green-2)", fontSize: 24 }}>{target}</b>
        </div>
        <div className="card" style={{ padding: "8px 14px", fontWeight: 800, color: "var(--purple-bright)" }}>
          {found.size}/{total}
        </div>
        <div className="card" style={{ padding: "8px 12px", fontWeight: 800 }}>⏱ {formatTime(ms)}</div>
      </div>
      <div style={{ display: "grid", gridTemplateColumns: `repeat(${n}, 1fr)`, gap: 4 }}>
        {grid.map((ch, i) => {
          const hit = found.has(i);
          return (
            <button key={i} onClick={() => tap(i)} style={{
              aspectRatio: "1", borderRadius: 8, fontWeight: 800, fontSize: n <= 8 ? 18 : 15,
              color: hit ? "#fff" : "var(--ink)",
              background: wrong === i ? "#f3b4b4" : hit ? "var(--green-2)" : "#fff",
              boxShadow: "0 1px 4px rgba(113,97,204,0.1)",
            }}>{ch}</button>
          );
        })}
      </div>
      <p className="muted" style={{ textAlign: "center", marginTop: 12, fontWeight: 700, fontSize: 13 }}>
        «{target}» harfining barchasini bosing
      </p>
    </div>
  );
}

function build(n: number) {
  const target = LETTERS[Math.floor(Math.random() * LETTERS.length)];
  const others = LETTERS.filter((l) => l !== target);
  const size = n * n;
  const total = Math.max(3, Math.round(size * 0.18));
  const grid: string[] = [];
  for (let i = 0; i < total; i++) grid.push(target);
  for (let i = total; i < size; i++) grid.push(others[Math.floor(Math.random() * others.length)]);
  return { grid: shuffle(grid), target, total };
}
