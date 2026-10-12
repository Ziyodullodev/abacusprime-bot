import { useStore } from "../lib/store";
import { Loader, ErrorBox } from "../components/ui";

export function Profile() {
  const { profile, loading, error, activeChild, setActiveChild, reload } = useStore();
  if (loading) return <Loader />;
  if (error || !profile) return <div className="screen"><ErrorBox message={error || "Xatolik"} onRetry={reload} /></div>;

  return (
    <div className="screen">
      <h1 className="title h1">Profil 👤</h1>
      <div className="card" style={{ marginBottom: 16, textAlign: "center" }}>
        <div style={{ width: 72, height: 72, borderRadius: "50%", margin: "0 auto 10px",
          background: "linear-gradient(150deg,var(--purple-soft),var(--purple-bright))",
          display: "grid", placeItems: "center", fontSize: 34 }}>👤</div>
        <div style={{ fontWeight: 900, fontSize: 19 }}>{profile.name}</div>
        {profile.username && <div className="muted" style={{ fontWeight: 700 }}>@{profile.username}</div>}
      </div>

      <h2 className="title h2">Farzandlar</h2>
      {profile.children.length === 0 ? (
        <div className="card"><p className="muted" style={{ fontWeight: 700, margin: 0 }}>
          Farzand qo'shilmagan. Botga kiring va farzandingiz kodini «🔎 Farzand natijasi» orqali kiriting.
        </p></div>
      ) : (
        profile.children.map((c) => {
          const active = activeChild?.id === c.id;
          return (
            <button key={c.id} onClick={() => setActiveChild(c)} className="card" style={{
              display: "block", width: "100%", textAlign: "left", marginBottom: 10,
              border: active ? "2px solid var(--green-2)" : "2px solid transparent",
            }}>
              <div className="row">
                <div style={{ fontSize: 30 }}>👶</div>
                <div style={{ flex: 1 }}>
                  <div style={{ fontWeight: 800 }}>{c.name}</div>
                  <div className="muted" style={{ fontWeight: 700, fontSize: 13 }}>{c.age} yosh · {c.category} · {c.region}</div>
                  <div className="muted" style={{ fontWeight: 700, fontSize: 12 }}>Kod: {c.code}</div>
                </div>
                {active && <div style={{ color: "var(--green-2)", fontWeight: 900 }}>✓</div>}
              </div>
            </button>
          );
        })
      )}
    </div>
  );
}
