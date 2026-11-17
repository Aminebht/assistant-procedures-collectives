-- Données structurées extraites des pièces : créances, baux, prêts.
-- Elles reprennent les chiffres du corpus ; chaque ligne pointe vers la pièce d'origine.

create table creances (
  id uuid primary key default gen_random_uuid(),
  dossier_id uuid not null references dossiers (id) on delete cascade,
  creancier text not null,
  nature text not null check (nature in ('privilegiee', 'chirographaire', 'nantie')),
  montant_declare numeric(14, 2) not null check (montant_declare >= 0),
  date_declaration date not null,
  document_id uuid references documents (id) on delete set null
);

create index creances_dossier_idx on creances (dossier_id);

create table baux (
  id uuid primary key default gen_random_uuid(),
  dossier_id uuid not null references dossiers (id) on delete cascade,
  lot text not null,
  adresse text not null,
  bailleur text not null,
  preneur text not null,
  sous_locataire text,
  loyer_annuel_ht numeric(12, 2) not null check (loyer_annuel_ht >= 0),
  date_effet date not null,
  document_id uuid references documents (id) on delete set null,
  unique (dossier_id, lot)
);

-- Un avenant change le loyer d'un bail à partir d'une date.
create table avenants_bail (
  id uuid primary key default gen_random_uuid(),
  bail_id uuid not null references baux (id) on delete cascade,
  date_effet date not null,
  ancien_loyer_annuel_ht numeric(12, 2) not null,
  nouveau_loyer_annuel_ht numeric(12, 2) not null,
  document_id uuid references documents (id) on delete set null
);

create table prets (
  id uuid primary key default gen_random_uuid(),
  dossier_id uuid not null references dossiers (id) on delete cascade,
  banque text not null,
  montant_initial numeric(14, 2) not null check (montant_initial > 0),
  taux_annuel numeric(5, 3) not null,
  duree_mois integer not null check (duree_mois > 0),
  date_debut date not null,
  date_fin date not null,
  echeance numeric(14, 2) not null,
  periodicite text not null check (periodicite in ('mensuelle', 'trimestrielle', 'annuelle', 'in fine')),
  document_id uuid references documents (id) on delete set null
);
