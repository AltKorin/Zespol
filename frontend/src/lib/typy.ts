export type Komunikat = { tekst: string; poziom: string };
export type Wspolne = {
  marka: string;
  demo: boolean;
  uzytkownik: { nazwa: string; rola: string } | null;
  komunikaty: Komunikat[];
  [klucz: string]: unknown;
};
