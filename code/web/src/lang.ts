import translations from "./ms.json";
let ms = false;
try {
  ms = localStorage.getItem("paw:language") === "ms";
} catch {
  /* private browsing */
}
document.documentElement.lang = ms ? "ms" : "en";
export const isMalay = () => ms;
export const bi = (en: string, malay: string) => (ms ? malay : en);
export const tr = (text: string) =>
  ms && Object.hasOwn(translations, text)
    ? translations[text as keyof typeof translations]
    : text;
export function setLocale(next: boolean) {
  ms = next;
  document.documentElement.lang = ms ? "ms" : "en";
  try {
    localStorage.setItem("paw:language", document.documentElement.lang);
  } catch {
    /* session only */
  }
}
