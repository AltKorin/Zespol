export const godz = (iso: string) => new Date(iso).toLocaleTimeString("pl-PL", { hour: "2-digit", minute: "2-digit" });
export const dzien = (iso: string) => new Date(iso).toLocaleDateString("pl-PL", { weekday: "short", day: "numeric", month: "short" });
export const dataKrotka = (iso: string) => new Date(iso).toLocaleDateString("pl-PL", { day: "2-digit", month: "2-digit", year: "numeric" });
const _zl = new Intl.NumberFormat("pl-PL", { style: "currency", currency: "PLN", maximumFractionDigits: 0 });
export const zl = (n: number) => _zl.format(n);
const _temu = new Intl.RelativeTimeFormat("pl-PL", { numeric: "auto" });
export function wzgledny(iso: string) {
  const min = Math.round((new Date(iso).getTime() - Date.now()) / 60000);
  if (Math.abs(min) < 60) return _temu.format(min, "minute");
  if (Math.abs(min) < 60 * 24) return _temu.format(Math.round(min / 60), "hour");
  return _temu.format(Math.round(min / 1440), "day");
}
