export function shuffle<T>(arr: T[]): T[] {
  const a = [...arr];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

export function range(n: number, start = 1): number[] {
  return Array.from({ length: n }, (_, i) => i + start);
}

export function gridSize(variant: string): number {
  const m = variant.match(/(\d+)\s*x\s*(\d+)/i);
  return m ? Number(m[1]) : 5;
}
