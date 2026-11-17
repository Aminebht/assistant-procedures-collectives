-- La base garde le cloisonnement que le back applique : une conversation ou une réunion ne
-- peut pas pointer vers le dossier d'une autre étude, ni une conversation vers l'utilisateur
-- d'une autre étude. Le back reste la première barrière (chaque requête filtre sur l'étude) ;
-- ces clés sont la dernière.
-- Aussi : l'indice de confiance borné à [0, 1], comme le dit le commentaire de la colonne, et
-- l'e-mail unique sans tenir compte de la casse, comme la connexion le compare.

begin;

alter table dossiers add constraint dossiers_id_etude_key unique (id, etude_id);
alter table users add constraint users_id_etude_key unique (id, etude_id);

alter table chats
  add constraint chats_dossier_meme_etude_fkey
    foreign key (dossier_id, etude_id) references dossiers (id, etude_id) on delete cascade,
  add constraint chats_user_meme_etude_fkey
    foreign key (user_id, etude_id) references users (id, etude_id);

-- `set null (dossier_id)` : à la suppression du dossier, la réunion reste dans son étude.
alter table reunions
  add constraint reunions_dossier_meme_etude_fkey
    foreign key (dossier_id, etude_id) references dossiers (id, etude_id) on delete set null (dossier_id);

alter table messages
  add constraint messages_confidence_check check (confidence between 0 and 1);

create unique index users_email_lower_key on users (lower(email));

commit;
