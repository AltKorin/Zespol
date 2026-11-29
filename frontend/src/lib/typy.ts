export type Komunikat = { tekst: string; poziom: string };
export type Odmiana = { jeden: string; wielu: string; dopelniacz?: string; dopelniacz_mn?: string };
export type Branza = { wykonawca: Odmiana; zlecenie: Odmiana; uczestnicy: string; rodzaje: { id: string; nazwa: string }[] };
export type Wspolne = {
  marka: string;
  branza: Branza;
  demo: boolean;
  uzytkownik: { nazwa: string; rola: string } | null;
  komunikaty: Komunikat[];
  nowe_zapytania: number;
  [klucz: string]: unknown;
};
export type Ton = "alarm" | "uwaga" | "ok" | "info" | "szary";
export type Wydarzenie = {
  id: number; tytul: string; rodzaj: string; miasto: string; start: string; koniec: string;
  status: string; status_nazwa: string; ton: Ton; bez_obsady: boolean; organizator: string;
  obsada: { nazwa: string; kolor: string | null }[]; obsadzone: number; wymagane: number;
};
