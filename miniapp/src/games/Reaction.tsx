import { useEffect, useMemo, useRef, useState } from "react";
import { GameProps } from "./engine";
import { haptic } from "../lib/telegram";

// Reaksiya: bir vaqtda bir nechta katak yonadi. Yonganini bossang o'chadi va o'rniga boshqasi yonadi.
// Belgilangan vaqt ichida imkon qadar ko'p to'g'ri bosish kerak. Ball = to'g'ri bosishlar soni.
// Variant: "<soniya>s-<jadval>" — masalan "30s-4x4". Doim 3 ta katak yonib turadi (jadvalga qarab moslanadi).
const DEFAULT = { seconds: 30, grid: 4, lit: 3 };

function parseVariant(variant: string) {
  const sec = variant.match(/(\d+)\s*s/i);
  const grid = variant.match(/(\d+)\s*x/i);
  const seconds = sec ? Number(sec[1]) : DEFAULT.seconds;
  const g = grid ? Number(grid[1]) : DEFAULT.grid;
  const lit = Math.min(DEFAULT.lit + Math.max(0, g - 4), g * g - 1); // kattaroq jadvalda biroz ko'proq
  return { seconds, grid: g, lit: Math.max(2, lit) };
}

function pickLit(size: number, count: number): Set<number> {
  const set = new Set<number>();
  while (set.size < count) set.add(Math.floor(Math.random() * size));
  return set;
}

export function Reaction({ variant, onFinish }: GameProps) {
  const { seconds, grid, lit } = useMemo(() => parseVariant(variant), [variant]);
  const size = grid * grid;
  const [active, setActive] = useState<Set<number>>(() => pickLit(size, lit));
  const [left, setLeft] = useState(seconds);
  const [score, setScore] = useState(0);
  const [miss, setMiss] = useState(0);
  const [flash, setFlash] = useState<number | null>(null);
  const reactions = useRef<number[]>([]);
  const litAt = useRef<number>(performance.now());
  const finished = useRef(false);

  useEffect(() => {
    const id = setInterval(() => {
      setLeft((t) => {
        if (t <= 1) { clearInterval(id); end(); return 0; }
        return t - 1;
      });
    }, 1000);
    return () => clearInterval(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function end() {
    if (finished.current) return;
    finished.current = true;
    const avg = reactions.current.length
      ? Math.round(reactions.current.reduce((a, b) => a + b, 0) / reactions.current.length) : 0;
    setScore((s) => { onFinish({ score: s, time_ms: seconds * 1000, mistakes: miss, extra: { avg_ms: avg } }); return s; });
  }

  function tap(i: number) {
    if (finished.current) return;
    if (active.has(i)) {
      haptic("light");
      reactions.current.push(performance.now() - litAt.current);
      litAt.current = performance.now();
      setScore((s) => s + 1);
      setActive((prev) => {
        const next = new Set(prev);
        next.delete(i);
        const empty: number[] = [];
        for (let k = 0; k < size; k++) if (!next.has(k)) empty.push(k);
        next.add(empty[Math.floor(Math.random() * empty.length)]);
        return next;
      });
    } else {
      haptic("error");
      setMiss((m) => m + 1);
      setFlash(i);
      setTimeout(() => setFlash((f) => (f === i ? null : f)), 180);
    }
  }

  return (
    <div>
      <div className="row" style={{ justifyContent: "space-between", marginBottom: 16 }}>
        <div className="card" style={{ padding: "8px 16px", fontWeight: 900, color: "var(--green-2)", fontSize: 22 }}>{score}</div>
        {miss > 0 && <div className="card" style={{ padding: "8px 14px", fontWeight: 800, color: "#e06d6d" }}>❌ {miss}</div>}
        <div className="card" style={{ padding: "8px 16px", fontWeight: 900, color: "var(--orange-deep)", fontSize: 22 }}>⏱ {left}</div>
      </div>
      <div style={{ display: "grid", gridTemplateColumns: `repeat(${grid}, 1fr)`, gap: grid <= 4 ? 10 : 7 }}>
        {Array.from({ length: size }, (_, i) => {
          const on = active.has(i);
          return (
            <button key={i} onPointerDown={() => tap(i)} style={{
              aspectRatio: "1", borderRadius: grid <= 4 ? 16 : 12,
              background: flash === i ? "#f3b4b4"
                : on ? "linear-gradient(180deg,var(--green-1),var(--green-2))" : "#eceafb",
              boxShadow: on ? "0 5px 12px var(--green-shadow)" : "inset 0 2px 6px rgba(113,97,204,0.08)",
              transition: "background .07s",
            }} />
          );
        })}
      </div>
      <p className="muted" style={{ textAlign: "center", marginTop: 14, fontWeight: 700, fontSize: 13 }}>
        Yonayotgan kataklarni imkon qadar tez bosing
      </p>
    </div>
  );
}
