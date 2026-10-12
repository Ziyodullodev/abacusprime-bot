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
  const scoreRef = useRef(0);
  const missRef = useRef(0);
  const reactions = useRef<number[]>([]);
  const lastTap = useRef<number>(performance.now());
  const finished = useRef(false);

  useEffect(() => {
    const id = setInterval(() => setLeft((t) => Math.max(0, t - 1)), 1000);
    return () => clearInterval(id);
  }, []);

  // Vaqt tugaganda yakunlaymiz (render paytida emas, effekt ichida).
  useEffect(() => {
    if (left > 0 || finished.current) return;
    finished.current = true;
    const list = reactions.current;
    const avg = list.length ? Math.round(list.reduce((a, b) => a + b, 0) / list.length) : 0;
    onFinish({ score: scoreRef.current, time_ms: seconds * 1000, mistakes: missRef.current, extra: { avg_ms: avg } });
  }, [left, seconds, onFinish]);

  function tap(i: number) {
    if (finished.current || left === 0) return;
    if (off.has(i)) {
      haptic("error");
      missRef.current += 1;
      setMiss(missRef.current);
      setFlash(i);
      setTimeout(() => setFlash((f) => (f === i ? null : f)), 160);
      return;
    }
    haptic("light");
    reactions.current.push(performance.now() - lastTap.current);
    lastTap.current = performance.now();
    scoreRef.current += 1;
    setScore(scoreRef.current);
    setOff((prev) => {
      const next = new Set(prev);
      next.add(i);
      return next.size >= size ? new Set() : next; // tur tugadi — hammasi qayta yonadi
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
