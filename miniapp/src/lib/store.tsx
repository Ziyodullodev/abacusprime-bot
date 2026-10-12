import { createContext, useContext, useEffect, useState, ReactNode } from "react";
import { api, Profile, Child } from "./api";

interface Store {
  profile: Profile | null;
  loading: boolean;
  error: string | null;
  activeChild: Child | null;
  setActiveChild: (c: Child | null) => void;
  reload: () => void;
}

const Ctx = createContext<Store>(null!);
const CHILD_KEY = "abacus.activeChildId";

export function StoreProvider({ children }: { children: ReactNode }) {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [activeChild, setActiveChildState] = useState<Child | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  function setActiveChild(c: Child | null) {
    setActiveChildState(c);
    try { c ? localStorage.setItem(CHILD_KEY, String(c.id)) : localStorage.removeItem(CHILD_KEY); } catch {}
  }

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const p = await api.me();
      setProfile(p);
      let saved: number | null = null;
      try { saved = Number(localStorage.getItem(CHILD_KEY)) || null; } catch {}
      const match = p.children.find((c) => c.id === saved) || p.children[0] || null;
      setActiveChildState(match);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Xatolik");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  return (
    <Ctx.Provider value={{ profile, loading, error, activeChild, setActiveChild, reload: load }}>
      {children}
    </Ctx.Provider>
  );
}

export const useStore = () => useContext(Ctx);
