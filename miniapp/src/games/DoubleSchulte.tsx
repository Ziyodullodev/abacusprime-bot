import { useMemo, useState } from "react";
import { GameProps, useTimer } from "./engine";
import { formatTime } from "../components/ui";
import { gridSize, range, shuffle } from "./common";
import { haptic } from "../lib/telegram";

// Ikkitalik Shulte: qora raqamlar o'sish (1→k), qizil raqamlar kamayish (k→1) tartibida navbatma-navbat.
export function DoubleSchulte({ variant, onFinish }: GameProps) {
  const n = gridSize(variant);
  const pairs = Math.floor((n * n) / 2);
  const layout = useMemo(() => {
    const blacks = range(pairs).map((v) => ({ v, color: "black" as const }));
    const reds = range(pairs).map((v) => ({ v, color: "red" as const }));
    return shuffle([...blacks, ...reds]);
  }, [pairs]);

  const [blackNext, setBlackNext] = useState(1);
  const [redNext, setRedNext] = useState(pairs);
  const [turn, setTurn] = useState<"black" | "red">("black");
  const [mistakes, setMistakes] = useState(0);
  const [flash, setFlash] = useState<string | null>(null);
  const done = blackNext > pairs && redNext < 1;
  const ms = useTimer(!done);

  function key(v: number, c: string) { return `${c}-${v}`; }

  function tap(v: number, color: "black" | "red") {
    if (done) return;
    const ok = color === turn && (color === "black" ? v === blackNext : v === redNext);
    if (!ok) { haptic("error"); setMistakes((m) => m + 1); setFlash(key(v, color)); setTimeout(() => setFlash(null), 220); return; }
    haptic("light");
    let nb = blackNext, nr = redNext;
    if (color === "black") { nb = blackNext + 1; setBlackNext(nb); } else { nr = redNext - 1; setRedNext(nr); }
    if (nb > pairs && nr < 1) { onFinish({ score: 0, time_ms: Math.round(ms), mistakes }); return; }
    setTurn(color === "black" ? "red" : "black");
  }

  const isDone = (v: number, c: "black" | "red") => c === "black" ? v < blackNext : v > redNext;

  return (
    <div>
      <div className="row" style={{ justifyContent: "space-between", marginBottom: 12 }}>
        <Badge color={turn === "black" ? "#2e2a45" : "#e06d6d"}>
          Navbat: <b>{turn === "black" ? `⚫ ${blackNext}` : `🔴 ${redNext}`}</b>
        </Badge>
        <Badge>⏱ {formatTime(ms)}</Badge>
        <Badge>❌ {mistakes}</Badge>
      </div>
      <div style={{ display: "grid", gridTemplateColumns: `repeat(${n}, 1fr)`, gap: 5 }}>
        {layout.map(({ v, color }) => {
          const fin = isDone(v, color);
          const k = key(v, color);
          return (
            <button key={k} onClick={() => tap(v, color)} style={{
              aspectRatio: "1", borderRadius: 10, fontWeight: 900, fontSize: n <= 5 ? 20 : 15,
              color: fin ? "#cfccdf" : color === "red" ? "#e06d6d" : "#2e2a45",
              background: flash === k ? "#f3b4b4" : fin ? "#f3f1fb" : "#fff",
              boxShadow: fin ? "none" : "0 2px 6px rgba(113,97,204,0.1)",
            }}>{v}</button>
          );
        })}
      </div>
      <p className="muted" style={{ textAlign: "center", marginTop: 14, fontWeight: 700, fontSize: 13 }}>
        ⚫ o'sish tartibida · 🔴 kamayish tartibida · navbatma-navbat
      </p>
    </div>
  );
}

function Badge({ children, color }: { children: React.ReactNode; color?: string }) {
  return <div className="card" style={{ padding: "8px 12px", fontWeight: 800, color: color || "var(--purple-bright)" }}>{children}</div>;
}
