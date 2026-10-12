import { ReactNode } from "react";

export function Loader() {
  return <div className="loader"><div className="spin" /></div>;
}

export function Header({ title, right }: { title: string; right?: ReactNode }) {
  return (
    <div className="row" style={{ marginBottom: 18 }}>
      <h1 className="title h1" style={{ margin: 0 }}>{title}</h1>
      <div className="spacer" />
      {right}
    </div>
  );
}

export function ErrorBox({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="card" style={{ textAlign: "center", marginTop: 40 }}>
      <div style={{ fontSize: 40 }}>😕</div>
      <p style={{ fontWeight: 800 }}>{message}</p>
      {onRetry && <button className="btn-ghost" onClick={onRetry}>Qayta urinish</button>}
    </div>
  );
}

export function formatTime(ms: number) {
  const s = Math.floor(ms / 1000);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}
