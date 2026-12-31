import { createSignal, onSettled } from "solid-js";

export type ThemeMode = "light" | "dark" | "system";

const LS_KEY = "sci-if-theme";

function detect(): ThemeMode {
  try {
    const saved = localStorage.getItem(LS_KEY);
    if (saved === "light" || saved === "dark" || saved === "system") return saved;
  } catch {
    /* storage unavailable */
  }
  return "system";
}

const [mode, setModeSignal] = createSignal<ThemeMode>(detect());

const media =
  typeof window !== "undefined" ? window.matchMedia("(prefers-color-scheme: dark)") : null;

function resolveDark(m: ThemeMode = mode()): boolean {
  if (m === "system") return media ? media.matches : false;
  return m === "dark";
}

function apply(m?: ThemeMode) {
  document.documentElement.dataset.theme = resolveDark(m) ? "dark" : "light";
}

// Initial apply + live-follow the OS scheme while in "system" mode.
onSettled(() => {
  apply();
  const onChange = () => {
    if (mode() === "system") apply();
  };
  media?.addEventListener("change", onChange);
  return () => media?.removeEventListener("change", onChange);
});

export function setTheme(next: ThemeMode) {
  setModeSignal(next);
  // Pass `next` explicitly: signal reads only update after flush, so
  // mode() would still return the previous value here (Solid 2.0 semantics).
  apply(next);
  try {
    localStorage.setItem(LS_KEY, next);
  } catch {
    /* ignore */
  }
}

export function cycleTheme() {
  // light -> dark -> system -> light
  const order: ThemeMode[] = ["light", "dark", "system"];
  setTheme(order[(order.indexOf(mode()) + 1) % order.length]);
}

export const themeMode = () => mode();
