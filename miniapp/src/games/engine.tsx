import { ComponentType, useCallback, useEffect, useRef, useState } from "react";
import { api, SubmitResponse } from "../lib/api";
import { useStore } from "../lib/store";
import { haptic } from "../lib/telegram";
import { formatTime } from "../components/ui";

export interface GameOutcome { score: number; time_ms: number; mistakes: number; extra?: { avg_ms?: number } & Record<string, unknown>; }

export interface GameProps {
  variant: string;
  onFinish: (o: GameOutcome) => void;
}

// Har bir o'yin shu bilan o'raladi: variant tanlash → o'ynash → natija topshirish → yakun.
export function GameShell({
  slug, title, variants, ranking, Render,
}: {
  slug: string; title: string; variants: string[]; ranking: string | null;
  Render: ComponentType<GameProps>;
}) {
  const { activeChild } = useStore();
  const [variant, setVariant] = useState(variants[0]);
  const [phase, setPhase] = useState<"intro" | "play" | "done">("intro");
  const [outcome, setOutcome] = useState<GameOutcome | null>(null);
  const [submit, setSubmit] = useState<SubmitResponse | null>(null);
  const [sending, setSending] = useState(false);

  const finish = useCallback(async (o: GameOutcome) => {
    setOutcome(o);
    setPhase("done");
    haptic("success");
    if (ranking === null) return; // mashq — saqlanmaydi
    setSending(true);
    try {
      const r = await api.submit({
        game: slug, variant, score: o.score, time_ms: o.time_ms, mistakes: o.mistakes,
        student_id: activeChild?.id ?? null, extra: o.extra,
      });
      setSubmit(r);
    } catch { /* natija saqlanmadi — ko'rsatmaymiz */ } finally { setSending(false); }
  }, [slug, variant, ranking, activeChild]);

  if (phase === "play") {
    return <div className="screen"><Render variant={variant} onFinish={finish} /></div>;
  }
  if (phase === "done" && outcome) {
    return <ResultScreen title={title} ranking={ranking} outcome={outcome} submit={submit} sending={sending}
      onAgain={() => { setOutcome(null); setSubmit(null); setPhase("play"); }} />;
  }
  return (
    <div className="screen">
      <h1 className="title h1">{title}</h1>
      <div className="card" style={{ marginBottom: 20 }}>
        <p className="muted" style={{ marginTop: 0, fontWeight: 700 }}>
          {activeChild ? `O'yinchi: ${activeChild.name}` : "O'yinchi: o'zingiz"}
        </p>
        {variants.length > 1 && (
          <>
            <p style={{ fontWeight: 800, marginBottom: 8 }}>Daraja:</p>
            <div className="row" style={{ flexWrap: "wrap", gap: 8 }}>
              {variants.map((v) => (
                <button key={v} onClick={() => setVariant(v)} className="pill"
                  style={{ background: v === variant ? "var(--green-2)" : "#e3dffb",
                    color: v === variant ? "#fff" : "var(--purple-bright)", boxShadow: "none", padding: "9px 16px" }}>
                  {v}
                </button>
              ))}
            </div>
          </>
        )}
      </div>
      <button className="btn-primary" onClick={() => setPhase("play")}>Boshlash ▶</button>
    </div>
  );
}

function ResultScreen({ title, ranking, outcome, submit, sending, onAgain }: {
  title: string; ranking: string | null; outcome: GameOutcome; submit: SubmitResponse | null; sending: boolean;
  onAgain: () => void;
}) {
  return (
    <div className="screen" style={{ textAlign: "center" }}>
      <h1 className="title h1">{title}</h1>
      <div className="card" style={{ padding: 28 }}>
        <div style={{ fontSize: 56, marginBottom: 8 }}>{submit?.is_record ? "🏆" : "🎉"}</div>
        {submit?.is_record && <p style={{ color: "var(--orange-deep)", fontWeight: 900, fontSize: 18 }}>Yangi rekord!</p>}
        <div className="row" style={{ justifyContent: "center", gap: 28, margin: "16px 0" }}>
          {ranking !== "time" && <Stat label="Ball" value={String(outcome.score)} />}
          {ranking === "time" && <Stat label="Vaqt" value={formatTime(outcome.time_ms)} />}
          {typeof outcome.extra?.avg_ms === "number" && outcome.extra.avg_ms > 0 &&
            <Stat label="O'rtacha" value={`${outcome.extra.avg_ms} ms`} />}
          {outcome.mistakes > 0 && <Stat label="Xato" value={String(outcome.mistakes)} />}
        </div>
        {ranking === null && <p className="muted" style={{ fontWeight: 700 }}>Mashq rejimi — natija saqlanmaydi</p>}
        {sending && <p className="muted">Saqlanmoqda…</p>}
        {submit?.rank && <p style={{ fontWeight: 800 }}>Reytingda: <b style={{ color: "var(--purple-bright)" }}>{submit.rank}</b>-o'rin</p>}
      </div>
      <button className="btn-primary" style={{ marginTop: 20 }} onClick={onAgain}>Yana o'ynash 🔄</button>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div style={{ fontSize: 30, fontWeight: 900, color: "var(--purple-bright)" }}>{value}</div>
      <div className="muted" style={{ fontWeight: 700, fontSize: 13 }}>{label}</div>
    </div>
  );
}

// Umumiy taymer hook (o'yin davomida sarflangan vaqt)
export function useTimer(running: boolean) {
  const [ms, setMs] = useState(0);
  const start = useRef(0);
  const raf = useRef(0);
  useEffect(() => {
    if (!running) return;
    start.current = performance.now() - ms;
    const tick = () => { setMs(performance.now() - start.current); raf.current = requestAnimationFrame(tick); };
    raf.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf.current);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [running]);
  return ms;
}
