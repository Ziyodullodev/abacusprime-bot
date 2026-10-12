import { useEffect, useMemo, useRef, useState } from "react";
import { GameProps } from "./engine";
import { haptic } from "../lib/telegram";

// Reaksiya (MindSkills uslubi): boshida BARCHA kataklar yonadi. Bosilgani o'chadi.
// Hammasi o'chgach, yangi tur boshlanadi — yana hammasi yonadi.
// Belgilangan vaqt ichida imkon qadar ko'p katak bosish kerak.
// Ball = to'g'ri bosishlar soni. "O'rtacha" — ketma-ket bosishlar orasidagi o'rtacha vaqt (ms).
const DEFAULT = { seconds: 30, grid: 4 };

function parseVariant(variant: string) {
  const sec = variant.match(/(\d+)\s*s/i);
  const grid = variant.match(/(\d+)\s*x/i);
  return { seconds: sec ? Number(sec[1]) : DEFAULT.seconds, grid: grid ? Number(grid[1]) : DEFAULT.grid };
}

export function Reaction({ variant, onFinish }: GameProps) {
  const { seconds, grid } = useMemo(() => parseVariant(variant), [variant]);
  const size = grid * grid;
  const [off, setOff] = useState<Set<number>>(new Set());
  const [left, setLeft] = useState(seconds);
  const [score, setScore] = useState(0);
  const [miss, setMiss] = useState(0);
  const [flash, setFlash] = useState<number | null>(null);
  const reactions = useRef<number[]>([]);
  const lastTap = useRef<number>(performance.now());
  const finished = useRef(false);

  useEffect(() => {
    const id = setInterval(() => {
      setLeft((t) => { if (t <= 1) { clearInterval(id); end(); return 0; } return t - 1; });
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
    if (off.has(i)) {
      haptic("error");
      setMiss((m) => m + 1);
      setFlash(i);
      setTimeout(() => setFlash((f) => (f === i ? null : f)), 160);
      return;
    }
    haptic("light");
    reactions.current.push(performance.now() - lastTap.current);
    lastTap.current = performance.now();
    setScore((s) => s + 1);
    setOff((prev) => {
      const next = new Set(prev);
      next.add(i);
      if (next.size >= size) return new Set(); // tur tugadi — hammasi qayta yonadi
      return next;
    });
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
          const on = !off.has(i);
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
