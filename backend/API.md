# API du backend

Préfixe `/api/v1` (seul `GET /health` est à la racine). Corps en JSON. Toutes les routes du
préfixe, sauf `POST /auth/login`, exigent l'en-tête `Authorization: Bearer <jeton>` (sinon
`401`). Chaque requête est cloisonnée à l'étude de l'utilisateur : un identifiant d'une autre
étude répond `404`, comme un identifiant inexistant (jamais `403`).

Les erreurs ont la forme `{ "error": "<message>" }`. Un corps, un paramètre ou une requête
invalide répond `400` avec `details` (les problèmes relevés par zod) ; un JSON malformé `400`,
un corps de plus de 1 Mo `413`, une route inconnue `404`.

## Authentification

| Méthode | Chemin | Corps | Réponse |
|---|---|---|---|
| POST | `/auth/login` | `{ email, password }` | `200 { token, user }` ou `401` |
| GET | `/users/me` | | `200 user` |

`user` : `{ id, email, prenom, nom, etude: { id, nom, slug } }`.

## Dossiers et pièces

| Méthode | Chemin | Réponse |
|---|---|---|
| GET | `/projects?archived=false` | `Dossier[]` |
| GET | `/projects/:id` | `Dossier` |
| GET | `/folders/project/:id` | `{ id, parent_id, nom }[]` |
| GET | `/documents/project/:id` | `Document[]` |
| GET | `/documents/:id/file` | le PDF (`application/pdf`) |

`Dossier` : `{ id, nom, debiteur, procedure, tribunal, numero_repertoire, date_ouverture,
date_publication_bodacc, documents_count, created_at, archived }`. `procedure` vaut
`sauvegarde`, `sauvegarde_acceleree`, `redressement_judiciaire`, `liquidation_judiciaire` ou
`plan_de_cession`.

`Document` : `{ id, folder_id, nom_fichier, type_piece, pages, taille_octets, created_at }`.

## Documents générés

| Méthode | Chemin | Corps | Réponse |
|---|---|---|---|
| GET | `/generated-documents/templates` | | `{ id, titre, description }[]` |
| GET | `/generated-documents/project/:id` | | `{ id, gabarit, nom_fichier, created_at }[]` |
| POST | `/generated-documents` | `{ project_id, gabarit }` | `201 { id, gabarit, nom_fichier, created_at }` ; `400` gabarit inconnu ; `404` dossier |
| GET | `/generated-documents/:id/file` | | le document (`text/markdown`) |

La date du document et de son nom de fichier est le jour à Paris.

## Réunions (page « Comptes rendus »)

| Méthode | Chemin | Corps | Réponse |
|---|---|---|---|
| GET | `/meetings?from=AAAA-MM-JJ&to=AAAA-MM-JJ` | | `Reunion[]` |
| POST | `/meetings` | `{ sujet, date, debut, fin, lien?, dossier_id? }` | `201 Reunion` ; `400` si `fin` ne suit pas `debut` ; `404` dossier |

`from`, `to` et `date` sont des jours `AAAA-MM-JJ` qui existent (`2026-02-30` : `400`) ;
`from` et `to` sont des jours de Paris, `to` inclus. `debut` et `fin` sont `HH:MM`, heure de
Paris. `sujet` : 1 à 200 caractères ; `lien` : une URL, ou vide.
`Reunion` : `{ id, sujet, debut, fin, lien, dossier: { id, nom } | null }` (`debut` et `fin`
en ISO 8601).

## Assistant (chatbot)

Pas de streaming : le front crée la conversation, envoie la question, puis interroge
`GET …/messages` jusqu'à ce que la réponse ne soit plus `pending`.

| Méthode | Chemin | Corps | Réponse |
|---|---|---|---|
| GET | `/chats?dossier_id=` | | `ChatResume[]`, les plus récentes d'abord (50 au plus) ; sans `dossier_id`, les conversations de portefeuille ; `404` dossier |
| PUT | `/chats` | `{ dossier_id? }` | `201 { id, dossier_id, created_at }` ; `400` si `dossier_id` n'est pas un uuid ; `404` dossier |
| POST | `/chats/:id/messages` | `{ content }` | `201 { user_message, assistant_message }` ; `404` conversation |
| GET | `/chats/:id/messages` | | `Message[]`, question avant réponse ; `404` conversation |

Sans `dossier_id` (absent ou `null`), la conversation porte sur tout le portefeuille de l'étude :
l'assistant retrouve lui-même le ou les dossiers concernés, et la réponse `dossier_id` vaut `null`.

Une conversation appartient à l'utilisateur qui l'a créée : un collègue de la même étude reçoit
`404`. `content` : 1 à 4 000 caractères (espaces de bord retirés). Chaque question est envoyée
seule à l'IA, sans les messages précédents.

`ChatResume` : `{ id, dossier_id, created_at, titre, derniere_activite }` ; `titre` est la
première question. L'historique ne liste que les conversations de l'utilisateur où une question
a été posée.

`Message` : `{ id, role, content, status, confidence, sources, verification, created_at }`.
- `role` : `user` ou `assistant` ;
- `status` : `pending`, `done` ou `error`. Une réponse peut rester `pending` jusqu'à
  `AI_TIMEOUT_MS` (240 s par défaut) quand un fournisseur fait attendre ; en `error`, `content`
  dit pourquoi (« Quota du fournisseur atteint… » si l'IA a manqué de quota). Une réponse encore
  `pending` une minute après ce délai (back arrêté pendant la rédaction) passe en `error` à la
  lecture suivante : le polling finit toujours ;
- `confidence` : nombre entre 0 et 1, ou `null`. C'est la part des montants et des dates de la
  réponse retrouvés tels quels dans les pièces citées (un chiffre calculé, comme un total, n'y
  figure pas) ; `null` quand la réponse n'a aucun montant ni date à vérifier, et pour une
  abstention ;
- `sources` : `{ document_id, nom_fichier, pages: number[] }[]`, les pièces que la réponse
  cite, dans l'ordre de ses renvois `[1]`, `[2]`… ; vide pour une abstention ;
- `verification` : `null`, sauf quand un second LLM vérifie la réponse (`VERIFICATEUR` dans
  `.env`) : `{ affirmations: [{ texte, renvois: number[], verdict, explication }], appuyees,
  total, modele }`. `verdict` vaut `confirmee`, `contredite` ou `non_trouvee` ; `renvois` sont
  les numéros des sources. `confidence` vaut alors `appuyees / total`.
