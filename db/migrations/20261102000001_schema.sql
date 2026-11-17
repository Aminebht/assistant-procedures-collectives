-- Schéma de la plateforme : études, utilisateurs, dossiers et pièces.
-- Chaque table métier porte (directement ou par son dossier) l'étude propriétaire :
-- toute lecture doit filtrer sur l'étude de l'utilisateur connecté.

create extension if not exists pgcrypto;

create table etudes (
  id uuid primary key default gen_random_uuid(),
  slug text not null unique,
  nom text not null,
  created_at timestamptz not null default now()
);

create table users (
  id uuid primary key default gen_random_uuid(),
  etude_id uuid not null references etudes (id),
  email text not null unique,
  password_hash text not null,
  prenom text not null,
  nom text not null,
  created_at timestamptz not null default now()
);

create type procedure_type as enum (
  'sauvegarde',
  'sauvegarde_acceleree',
  'redressement_judiciaire',
  'liquidation_judiciaire',
  'plan_de_cession'
);

create table dossiers (
  id uuid primary key default gen_random_uuid(),
  etude_id uuid not null references etudes (id),
  nom text not null,
  debiteur text not null,
  siren text,
  procedure procedure_type not null,
  tribunal text not null,
  date_ouverture date not null,
  date_publication_bodacc date,
  numero_repertoire text not null,
  archived_at timestamptz,
  created_at timestamptz not null default now()
);

create index dossiers_etude_idx on dossiers (etude_id);

create table folders (
  id uuid primary key default gen_random_uuid(),
  dossier_id uuid not null references dossiers (id) on delete cascade,
  parent_id uuid references folders (id) on delete cascade,
  nom text not null,
  unique (dossier_id, parent_id, nom)
);

create type type_piece as enum (
  'annonce_bodacc',
  'jugement',
  'requete',
  'comptes_annuels',
  'bail',
  'avenant',
  'contrat_de_pret',
  'tableau_amortissement',
  'declaration_de_creance',
  'etat_du_passif',
  'offre_de_reprise',
  'rapport',
  'compte_rendu',
  'communique'
);

create table documents (
  id uuid primary key default gen_random_uuid(),
  dossier_id uuid not null references dossiers (id) on delete cascade,
  folder_id uuid references folders (id) on delete set null,
  nom_fichier text not null,
  -- Chemin relatif au dossier corpus/pdf/.
  chemin text not null unique,
  type_piece type_piece not null,
  pages integer not null check (pages > 0),
  taille_octets integer not null check (taille_octets >= 0),
  created_at timestamptz not null default now()
);

create index documents_dossier_idx on documents (dossier_id);
