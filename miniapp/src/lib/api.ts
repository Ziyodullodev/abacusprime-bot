import { getInitData } from "./telegram";

const BASE = "/api";

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(BASE + path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      "X-Telegram-Init-Data": getInitData(),
      ...(options.headers || {}),
    },
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error((data as any).error || "Xatolik yuz berdi");
  return data as T;
}

export interface Child { id: number; code: string; name: string; age: number; category: string; region: string; }
export interface Profile { name: string; username: string; is_admin: boolean; children: Child[]; }
export interface GameInfo { slug: string; title: string; category: string; variants: string[]; ranking: string | null; }
export interface ResultRow { score: number; time_ms: number; mistakes: number; created_at: string; }
export interface LeaderRow { rank: number; name: string; score: number; time_ms: number; mistakes: number; is_student: boolean; }
export interface SubmitResponse { id: number; is_record: boolean; rank?: number; }
export interface StageResult { stage: number; status: string; published: boolean; score: number | null; time_seconds: number | null; rank: number | null; }
export interface CompetitionResults { student: { id: number; name: string; code: string; category: string }; stages: StageResult[]; }

export const api = {
  catalog: () => request<{ games: GameInfo[] }>("/games/"),
  me: () => request<Profile>("/me/"),
  submit: (body: { game: string; variant: string; score: number; time_ms: number; mistakes: number; student_id: number | null; extra?: object }) =>
    request<SubmitResponse>("/submit/", { method: "POST", body: JSON.stringify(body) }),
  records: (game: string, variant: string, studentId: number | null) =>
    request<{ best: ResultRow | null; recent: ResultRow[] }>(
      `/records/?game=${game}&variant=${variant}${studentId ? `&student_id=${studentId}` : ""}`),
  leaderboard: (game: string, variant: string) =>
    request<{ rows: LeaderRow[] }>(`/leaderboard/?game=${game}&variant=${variant}`),
  competition: (studentId: number) => request<CompetitionResults>(`/competition/?student_id=${studentId}`),
};
