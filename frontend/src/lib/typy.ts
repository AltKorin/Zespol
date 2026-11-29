export type Komunikat = { tekst: string; poziom: string };
export type Odmiana = { jeden: string; wielu: string; dopelniacz?: string; dopelniacz_mn?: string };
export type Branza = { wykonawca: Odmiana; zlecenie: Odmiana; uczestnicy: string; rodzaje: { id: string; nazwa: string }[] };
export type Wspolne = {
  marka: string;
  branza: Branza;
  demo: boolean;
  uzytkownik: { nazwa: string; rola: string } | null;
  komunikaty: Komunikat[];
  [klucz: string]: unknown;
};
