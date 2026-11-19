-- Détail de l'indice quand un second LLM vérifie la réponse (VERIFICATEUR dans .env) :
-- { affirmations: [{ texte, renvois: [int], verdict, explication }], appuyees, total, modele }.
-- null : pas de vérification (désactivée, en panne, abstention, réponse sans citation).

begin;

alter table messages add column if not exists verification jsonb;

commit;
