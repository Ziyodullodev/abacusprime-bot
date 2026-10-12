export function Friends() {
  return (
    <div className="screen">
      <h1 className="title h1">Do'stlar 👥</h1>
      <div className="card" style={{ textAlign: "center", padding: 32, marginTop: 20 }}>
        <div style={{ fontSize: 56, marginBottom: 12 }}>🤝</div>
        <h2 style={{ color: "var(--purple-bright)", fontWeight: 900, margin: "0 0 8px" }}>Multiplayer</h2>
        <p className="muted" style={{ fontWeight: 700, lineHeight: 1.5 }}>
          Tez orada! Do'stlaringiz bilan real vaqtda bellashish, birga o'ynash va natijalarni
          solishtirish imkoniyati qo'shiladi.
        </p>
      </div>
    </div>
  );
}
