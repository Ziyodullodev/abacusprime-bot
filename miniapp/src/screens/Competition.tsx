import { useEffect, useState } from "react";
import { api, CompetitionResults } from "../lib/api";
import { useStore } from "../lib/store";
import { Loader, ErrorBox } from "../components/ui";
import { ChildBadge } from "../components/ChildBadge";

export function Competition() {
  const { activeChild, profile } = useStore();
  const [data, setData] = useState<CompetitionResults | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!activeChild) { setData(null); return; }
    setLoading(true); setError(null);
    api.competition(activeChild.id).then(setData).catch((e) => setError(e.message)).finally(() => setLoading(false));
  }, [activeChild]);

  return (
    <div className="screen">
      <div className="row" style={{ marginBottom: 18 }}>
        <h1 className="title h1" style={{ margin: 0 }}>Musobaqa 🥇</h1>
        <div className="spacer" />
        <ChildBadge />
      </div>
      {!activeChild ? (
        <div className="card"><p className="muted" style={{ fontWeight: 700, margin: 0 }}>
          {profile?.children.length ? "Yuqoridan farzandni tanlang." : "Farzand qo'shilmagan. Botda kodni kiriting."}
        </p></div>
      ) : loading ? <Loader /> : error ? <ErrorBox message={error} /> : data && (
        <>
          <div className="card" style={{ marginBottom: 16 }}>
            <div style={{ fontWeight: 900, fontSize: 18 }}>{data.student.name}</div>
            <div className="muted" style={{ fontWeight: 700 }}>{data.student.category} · Kod: {data.student.code}</div>
          </div>
          {data.stages.length === 0 ? (
            <div className="card"><p className="muted" style={{ fontWeight: 700, margin: 0 }}>Hali bosqichlarda ishtirok yo'q.</p></div>
          ) : data.stages.map((s) => (
            <div key={s.stage} className="card" style={{ marginBottom: 10 }}>
              <div className="row">
                <div style={{ fontWeight: 900, color: "var(--purple-bright)" }}>{s.stage}-bosqich</div>
                <div className="spacer" />
                <StatusTag status={s.status} />
              </div>
              {!s.published ? (
                <p className="muted" style={{ fontWeight: 700, margin: "8px 0 0" }}>Natija hali e'lon qilinmagan</p>
              ) : s.score !== null ? (
                <div className="row" style={{ gap: 20, marginTop: 10 }}>
                  <Metric label="Ball" value={String(s.score)} />
                  {s.time_seconds !== null && <Metric label="Vaqt" value={`${Math.floor(s.time_seconds / 60)}:${String(s.time_seconds % 60).padStart(2, "0")}`} />}
                  {s.rank !== null && <Metric label="O'rin" value={`${s.rank}`} />}
                </div>
              ) : <p className="muted" style={{ margin: "8px 0 0", fontWeight: 700 }}>Natija kiritilmagan</p>}
            </div>
          ))}
        </>
      )}
    </div>
  );
}

function StatusTag({ status }: { status: string }) {
  const map: Record<string, [string, string]> = {
    registered: ["Ro'yxatda", "#9485e9"], passed: ["O'tdi 🎉", "#6dcd96"], eliminated: ["Ishtirok 🌟", "#e6b84a"],
  };
  const [text, color] = map[status] || [status, "#9485e9"];
  return <span style={{ background: color, color: "#fff", fontWeight: 800, fontSize: 12, padding: "4px 10px", borderRadius: 10 }}>{text}</span>;
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <div style={{ fontSize: 24, fontWeight: 900, color: "var(--purple-bright)" }}>{value}</div>
      <div className="muted" style={{ fontWeight: 700, fontSize: 12 }}>{label}</div>
    </div>
  );
}
