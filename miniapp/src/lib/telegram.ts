// Telegram WebApp SDK bilan ishlash. Brauzerda ochilsa (dev), xavfsiz fallback.
interface TgWebApp {
  initData: string;
  initDataUnsafe: { user?: { id: number; first_name?: string; username?: string } };
  colorScheme: "light" | "dark";
  themeParams: Record<string, string>;
  ready(): void;
  expand(): void;
  disableVerticalSwipes?(): void;
  HapticFeedback?: { impactOccurred(s: string): void; notificationOccurred(t: string): void };
  BackButton: { show(): void; hide(): void; onClick(cb: () => void): void; offClick(cb: () => void): void };
}

export const tg: TgWebApp | undefined = (window as any).Telegram?.WebApp;

export function initTelegram() {
  if (!tg) return;
  tg.ready();
  tg.expand();
  tg.disableVerticalSwipes?.();
}

// Dev rejimida (brauzer) test initData'ni .env orqali berish mumkin.
export function getInitData(): string {
  if (tg?.initData) return tg.initData;
  return (import.meta.env.VITE_DEV_INIT_DATA as string) || "";
}

export function haptic(kind: "light" | "medium" | "heavy" | "success" | "error" = "light") {
  if (!tg?.HapticFeedback) return;
  if (kind === "success" || kind === "error") tg.HapticFeedback.notificationOccurred(kind);
  else tg.HapticFeedback.impactOccurred(kind);
}

export function useBackButton(onBack: () => void, visible: boolean) {
  if (!tg) return;
  if (visible) {
    tg.BackButton.show();
    tg.BackButton.onClick(onBack);
  } else {
    tg.BackButton.hide();
  }
}
