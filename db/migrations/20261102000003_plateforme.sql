-- Ce que la plateforme produit : réunions, documents générés, conversations de l'assistant.

create table reunions (
  id uuid primary key default gen_random_uuid(),
  etude_id uuid not null references etudes (id),
  dossier_id uuid references dossiers (id) on delete set null,
  sujet text not null,
  debut timestamptz not null,
  fin timestamptz not null check (fin > debut),
  lien text,
  created_by uuid not null references users (id),
  created_at timestamptz not null default now()
);

create index reunions_etude_debut_idx on reunions (etude_id, debut);

create table documents_generes (
  id uuid primary key default gen_random_uuid(),
  dossier_id uuid not null references dossiers (id) on delete cascade,
  gabarit text not null,
  nom_fichier text not null,
  contenu text not null,
  created_by uuid not null references users (id),
  created_at timestamptz not null default now()
);

create index documents_generes_dossier_idx on documents_generes (dossier_id);

create table chats (
  id uuid primary key default gen_random_uuid(),
  etude_id uuid not null references etudes (id),
  user_id uuid not null references users (id),
  dossier_id uuid references dossiers (id) on delete cascade,
  created_at timestamptz not null default now()
);

create type message_role as enum ('user', 'assistant');
create type message_status as enum ('pending', 'done', 'error');

create table messages (
  id uuid primary key default gen_random_uuid(),
  chat_id uuid not null references chats (id) on delete cascade,
  role message_role not null,
  content text not null default '',
  status message_status not null default 'done',
  -- Indice de confiance affiché par l'assistant, entre 0 et 1.
  confidence real,
  -- [{ document_id, nom_fichier, pages: [int] }]
  sources jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now()
);

create index messages_chat_idx on messages (chat_id, created_at);
