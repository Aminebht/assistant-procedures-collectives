-- Généré par corpus/build/generer.py : ne pas modifier à la main.

insert into etudes (id, slug, nom) values
  ('249dbf92-042c-5a49-8664-fca54724a873', 'etude-a', 'Étude A — Martin (fictive)'),
  ('ad8a238b-95db-5053-a59f-724b41ecbe73', 'etude-b', 'Étude B — Durand (fictive)');

insert into users (id, etude_id, email, password_hash, prenom, nom) values
  ('e5070272-2e85-5ccc-94bc-c9d4981495a5', '249dbf92-042c-5a49-8664-fca54724a873', 'aj.martin@etude-a.test', crypt('motdepasse-a', gen_salt('bf')), 'Claire', 'Martin'),
  ('65a3dceb-dba6-58c6-81c2-a3301c8d1167', 'ad8a238b-95db-5053-a59f-724b41ecbe73', 'aj.durand@etude-b.test', crypt('motdepasse-b', gen_salt('bf')), 'Paul', 'Durand');

insert into dossiers (id, etude_id, nom, debiteur, siren, procedure, tribunal, date_ouverture, date_publication_bodacc, numero_repertoire) values
  ('4274823c-1c6e-5c9d-8ee2-42fd15d554fa', '249dbf92-042c-5a49-8664-fca54724a873', 'Camaïeu', 'ACIAM (enseigne Camaïeu)', '881209647', 'liquidation_judiciaire', 'Tribunal de commerce de Lille Métropole', '2022-08-01', '2022-08-10', '2022-LJ-0412'),
  ('1d793e43-32df-523c-9975-e3259c9e506e', '249dbf92-042c-5a49-8664-fca54724a873', 'Go Sport', 'Groupe Go Sport', '958808776', 'plan_de_cession', 'Tribunal de commerce de Grenoble', '2023-01-19', '2023-01-27', '2023-RJ-0057'),
  ('15238ef6-af58-55b1-8232-aeefd96ea0db', 'ad8a238b-95db-5053-a59f-724b41ecbe73', 'Orpea', 'ORPEA SA', '401251566', 'sauvegarde_acceleree', 'Tribunal de commerce spécialisé de Nanterre', '2023-03-24', '2023-04-04', '2023-SA-0019');

insert into folders (id, dossier_id, parent_id, nom) values
  ('e9951df5-0191-551f-85a0-c4844ded99ae', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', null, 'Procédure'),
  ('b406314b-2baa-5ef5-8bc6-17aa7547067b', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', null, 'Comptabilité'),
  ('f42505c6-731e-5da4-bcaf-b77df22df300', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', null, 'Baux'),
  ('62387642-e03a-598e-936a-aaf1aa9f7a3b', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', null, 'Financements'),
  ('4f074a51-ce6c-5e8d-9c3e-76930002eb17', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', null, 'Créances'),
  ('5851d3c4-9846-519e-a71a-9e4c18995382', '1d793e43-32df-523c-9975-e3259c9e506e', null, 'Procédure'),
  ('422ce9f4-607a-50fc-adee-f2a17a799ae9', '1d793e43-32df-523c-9975-e3259c9e506e', null, 'Comptabilité'),
  ('b0e561cc-77f7-5d84-8b5e-1526cebb078a', '1d793e43-32df-523c-9975-e3259c9e506e', null, 'Offres de reprise'),
  ('3f9defcf-653a-55e5-b4b0-330d677926d2', '1d793e43-32df-523c-9975-e3259c9e506e', null, 'Créances'),
  ('11793f60-7c59-5795-b066-9695d6b5c596', '15238ef6-af58-55b1-8232-aeefd96ea0db', null, 'Procédure'),
  ('1ddb9ae6-d185-5f1b-a48f-a69a19c2fde2', '15238ef6-af58-55b1-8232-aeefd96ea0db', null, 'Immobilier'),
  ('75b03862-1cec-5780-9a4d-82df693878aa', '15238ef6-af58-55b1-8232-aeefd96ea0db', null, 'Financements'),
  ('8b7d12cd-1523-5977-b8e5-37dd68dd3515', '15238ef6-af58-55b1-8232-aeefd96ea0db', null, 'Passif'),
  ('2e682b9e-ca69-5b37-84f2-3a4c69f38498', '15238ef6-af58-55b1-8232-aeefd96ea0db', null, 'Réunions');

insert into documents (id, dossier_id, folder_id, nom_fichier, chemin, type_piece, pages, taille_octets) values
  ('fa7f14d6-524b-57e0-8291-0af5440ccf20', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'e9951df5-0191-551f-85a0-c4844ded99ae', 'BODACC – ouverture du redressement judiciaire (10-08-2022).pdf', 'camaieu/procedure/bodacc-ouverture-rj.pdf', 'annonce_bodacc', 1, 26829),
  ('ebea8b3b-902e-5069-8be5-6c9d478c150a', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'e9951df5-0191-551f-85a0-c4844ded99ae', 'BODACC – conversion en liquidation judiciaire (07-10-2022).pdf', 'camaieu/procedure/bodacc-conversion-lj.pdf', 'annonce_bodacc', 1, 26841),
  ('07b5e73d-4da3-5f12-9292-dc82f7f325d7', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'e9951df5-0191-551f-85a0-c4844ded99ae', 'Demande d''ouverture d''un redressement judiciaire – ACIAM.pdf', 'camaieu/procedure/demande-ouverture-rj.pdf', 'requete', 2, 32852),
  ('5d9b9880-fa0f-58bf-99de-7d4bff5fb996', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'b406314b-2baa-5ef5-8bc6-17aa7547067b', 'Comptes annuels – exercice clos le 31-03-2021.pdf', 'camaieu/comptabilite/comptes-2021.pdf', 'comptes_annuels', 1, 29464),
  ('d78bc1b4-2c5e-5162-8e16-98628d914f2c', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'b406314b-2baa-5ef5-8bc6-17aa7547067b', 'Comptes annuels – exercice clos le 31-03-2022.pdf', 'camaieu/comptabilite/comptes-2022.pdf', 'comptes_annuels', 2, 80756),
  ('7f15a739-904f-517a-9aee-e7cff41dde2c', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'e9951df5-0191-551f-85a0-c4844ded99ae', 'Note – chronologie publique de la procédure Camaïeu.pdf', 'camaieu/procedure/note-chronologie-publique.pdf', 'rapport', 1, 29316),
  ('bb99ea7a-3965-5452-8f76-bb91bd5e0031', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'f42505c6-731e-5da4-bcaf-b77df22df300', 'Bail commercial – lot 3 – Lille.pdf', 'camaieu/baux/bail-lot-3.pdf', 'bail', 2, 28500),
  ('5183b46d-fabf-56ae-8cea-fe9218fb85eb', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'f42505c6-731e-5da4-bcaf-b77df22df300', 'Bail commercial – lot 7 – Roubaix.pdf', 'camaieu/baux/bail-lot-7.pdf', 'bail', 2, 29006),
  ('d5ce8cad-e4e4-5343-a29e-66581b36e65c', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'f42505c6-731e-5da4-bcaf-b77df22df300', 'Bail commercial – lot 12 – Valenciennes.pdf', 'camaieu/baux/bail-lot-12.pdf', 'bail', 2, 28653),
  ('b361241f-bcf0-5cb2-bda9-055a3c066d44', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'f42505c6-731e-5da4-bcaf-b77df22df300', 'Bail commercial – lot 15 – Amiens.pdf', 'camaieu/baux/bail-lot-15.pdf', 'bail', 2, 28975),
  ('49f8a1df-5c0b-52cf-b19b-efc40ecb2251', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'f42505c6-731e-5da4-bcaf-b77df22df300', 'Bail commercial – lot 21 – Arras.pdf', 'camaieu/baux/bail-lot-21.pdf', 'bail', 2, 28579),
  ('f5306a72-d027-57a9-ba76-0dd92f85340e', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'f42505c6-731e-5da4-bcaf-b77df22df300', 'Bail commercial – lot 28 – Dunkerque.pdf', 'camaieu/baux/bail-lot-28.pdf', 'bail', 2, 29103),
  ('a679994f-b105-5c4c-ab5e-e59c165dbff7', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'f42505c6-731e-5da4-bcaf-b77df22df300', 'Avenant n° 1 – bail du lot 12 – Valenciennes.pdf', 'camaieu/baux/avenant-1-lot-12.pdf', 'avenant', 1, 25582),
  ('258d6bf3-6d61-56a6-8458-a6540f3a7d1a', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', '62387642-e03a-598e-936a-aaf1aa9f7a3b', 'Contrat de prêt – Banque Lys & Deûle.pdf', 'camaieu/financements/contrat-pret-lys-deule.pdf', 'contrat_de_pret', 1, 26735),
  ('fe6d4b0f-ffc6-5072-b2ed-e4a44b772862', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', '62387642-e03a-598e-936a-aaf1aa9f7a3b', 'Contrat de prêt – Banque Ferrand-Vallier.pdf', 'camaieu/financements/contrat-pret-ferrand-vallier.pdf', 'contrat_de_pret', 1, 26825),
  ('ba48ac36-6502-53d4-b156-3361fd8f51d8', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', '62387642-e03a-598e-936a-aaf1aa9f7a3b', 'Tableau d''amortissement – Banque Lys & Deûle (scan).pdf', 'camaieu/financements/tableau-amortissement-lys-deule.pdf', 'tableau_amortissement', 2, 128875),
  ('0f0636ba-d341-58fd-ab17-8360528bf6b1', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', '62387642-e03a-598e-936a-aaf1aa9f7a3b', 'Tableau d''amortissement – Banque Ferrand-Vallier (scan).pdf', 'camaieu/financements/tableau-amortissement-ferrand-vallier.pdf', 'tableau_amortissement', 3, 248284),
  ('837150de-b628-5750-af47-fa9371669f64', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', '4f074a51-ce6c-5e8d-9c3e-76930002eb17', 'Déclaration de créance – URSSAF Nord-Pas-de-Calais.pdf', 'camaieu/creances/declaration-urssaf.pdf', 'declaration_de_creance', 1, 25697),
  ('0d8d6396-a36c-5eeb-9261-7034ecf2d9e2', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', '4f074a51-ce6c-5e8d-9c3e-76930002eb17', 'Déclaration complémentaire – URSSAF Nord-Pas-de-Calais.pdf', 'camaieu/creances/declaration-urssaf-complementaire.pdf', 'declaration_de_creance', 1, 25887),
  ('7fe24ada-b018-5764-9cf1-7a0d15f23085', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', '4f074a51-ce6c-5e8d-9c3e-76930002eb17', 'Déclaration de créance – SCI Les Arcades du Nord.pdf', 'camaieu/creances/declaration-arcades.pdf', 'declaration_de_creance', 1, 25840),
  ('27e2e80e-f3c9-5c05-bb63-1d317d5aec34', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', '4f074a51-ce6c-5e8d-9c3e-76930002eb17', 'Déclaration de créance – Textiles Moreau-Lambert.pdf', 'camaieu/creances/declaration-textiles.pdf', 'declaration_de_creance', 1, 25837),
  ('ac720959-1aeb-59ff-838a-83091a8e8196', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', '4f074a51-ce6c-5e8d-9c3e-76930002eb17', 'Déclaration de créance – Banque Lys & Deûle.pdf', 'camaieu/creances/declaration-banque.pdf', 'declaration_de_creance', 1, 26140),
  ('64146d65-e0c7-56cb-ba9a-45bcc5d8a8a8', '1d793e43-32df-523c-9975-e3259c9e506e', '5851d3c4-9846-519e-a71a-9e4c18995382', 'BODACC – ouverture du redressement judiciaire (27-01-2023).pdf', 'gosport/procedure/bodacc-ouverture-rj.pdf', 'annonce_bodacc', 1, 26740),
  ('3155b891-37f9-5140-8f3f-ea018807d66f', '1d793e43-32df-523c-9975-e3259c9e506e', '5851d3c4-9846-519e-a71a-9e4c18995382', 'BODACC – ouverture du RJ de Go Sport France (03-02-2023).pdf', 'gosport/procedure/bodacc-ouverture-rj-go-sport-france.pdf', 'annonce_bodacc', 1, 26708),
  ('298265e5-c3c8-5bc3-bff7-bd10935e9336', '1d793e43-32df-523c-9975-e3259c9e506e', '5851d3c4-9846-519e-a71a-9e4c18995382', 'BODACC – jugement arrêtant le plan de cession (05-05-2023).pdf', 'gosport/procedure/bodacc-plan-de-cession.pdf', 'annonce_bodacc', 1, 27269),
  ('9ec8aec2-8c1a-5fe8-8f35-e9899f4d0164', '1d793e43-32df-523c-9975-e3259c9e506e', '422ce9f4-607a-50fc-adee-f2a17a799ae9', 'Comptes annuels Go Sport France – exercice 2021.pdf', 'gosport/comptabilite/comptes-2021.pdf', 'comptes_annuels', 1, 26445),
  ('e8744d25-bb7c-543d-b036-da27de60ece6', '1d793e43-32df-523c-9975-e3259c9e506e', '422ce9f4-607a-50fc-adee-f2a17a799ae9', 'Comptes annuels Go Sport France – exercice 2022.pdf', 'gosport/comptabilite/comptes-2022.pdf', 'comptes_annuels', 1, 26481),
  ('7f2745e3-1fe1-5a05-8b8b-ec73f4ea1c0a', '1d793e43-32df-523c-9975-e3259c9e506e', 'b0e561cc-77f7-5d84-8b5e-1526cebb078a', 'Rapport du mandataire judiciaire sur les offres.pdf', 'gosport/offres/rapport-mandataire-offres.pdf', 'rapport', 1, 28907),
  ('9b3e470e-c2f4-5068-8d7e-589d35c0baf2', '1d793e43-32df-523c-9975-e3259c9e506e', 'b0e561cc-77f7-5d84-8b5e-1526cebb078a', 'Offre de reprise – Sportéa Reprise (initiale, 03-04-2023).pdf', 'gosport/offres/offre-sportea-initiale.pdf', 'offre_de_reprise', 1, 26859),
  ('3ebe06ab-f202-5340-bdef-03fa6c3b748e', '1d793e43-32df-523c-9975-e3259c9e506e', 'b0e561cc-77f7-5d84-8b5e-1526cebb078a', 'Offre de reprise – Sportéa Reprise (améliorée, 17-04-2023).pdf', 'gosport/offres/offre-sportea-amelioree.pdf', 'offre_de_reprise', 1, 26922),
  ('d4112d5d-c9dc-5daa-9598-fa2d22155bef', '1d793e43-32df-523c-9975-e3259c9e506e', 'b0e561cc-77f7-5d84-8b5e-1526cebb078a', 'Offre de reprise – Outdoor Dauphiné Partenaires (10-04-2023).pdf', 'gosport/offres/offre-outdoor-dauphine.pdf', 'offre_de_reprise', 1, 25999),
  ('b5f6592d-d1b9-517a-accb-634ff666348c', '1d793e43-32df-523c-9975-e3259c9e506e', '3f9defcf-653a-55e5-b4b0-330d677926d2', 'Déclaration de créance – URSSAF Rhône-Alpes.pdf', 'gosport/creances/declaration-urssaf.pdf', 'declaration_de_creance', 1, 25910),
  ('cd06f240-0fc9-5405-a1c4-213428d437a6', '1d793e43-32df-523c-9975-e3259c9e506e', '3f9defcf-653a-55e5-b4b0-330d677926d2', 'Déclaration de créance – Montagne Équipement Import.pdf', 'gosport/creances/declaration-montagne-equipement.pdf', 'declaration_de_creance', 1, 25673),
  ('79bc91fd-99c9-519b-9e36-210b4ceaf345', '1d793e43-32df-523c-9975-e3259c9e506e', '3f9defcf-653a-55e5-b4b0-330d677926d2', 'Déclaration de créance – SCI Parc des Alpes Commerce.pdf', 'gosport/creances/declaration-parc-des-alpes.pdf', 'declaration_de_creance', 1, 25610),
  ('6d7f107d-8cac-52aa-a081-a7249be20226', '15238ef6-af58-55b1-8232-aeefd96ea0db', '11793f60-7c59-5795-b066-9695d6b5c596', 'BODACC – ouverture de la sauvegarde accélérée (04-04-2023).pdf', 'orpea/procedure/bodacc-ouverture-sauvegarde-acceleree.pdf', 'annonce_bodacc', 1, 26579),
  ('99f79d49-cb2b-553f-802a-01a2ac69873a', '15238ef6-af58-55b1-8232-aeefd96ea0db', '11793f60-7c59-5795-b066-9695d6b5c596', 'BODACC – jugement arrêtant le plan de sauvegarde accélérée (03-08-2023).pdf', 'orpea/procedure/bodacc-arrete-du-plan.pdf', 'annonce_bodacc', 1, 26809),
  ('32541861-9fe6-5749-9356-8b535949e86c', '15238ef6-af58-55b1-8232-aeefd96ea0db', '11793f60-7c59-5795-b066-9695d6b5c596', 'Note – le plan de sauvegarde accélérée et les classes de parties affectées.pdf', 'orpea/procedure/note-plan-et-classes.pdf', 'rapport', 2, 29585),
  ('2bb38c4c-4a46-56ba-b45c-96f9ff62185a', '15238ef6-af58-55b1-8232-aeefd96ea0db', '1ddb9ae6-d185-5f1b-a48f-a69a19c2fde2', 'Bail d''établissement – lot 101 – Rueil-Malmaison.pdf', 'orpea/immobilier/bail-lot-101.pdf', 'bail', 2, 29201),
  ('92bb72b3-a699-5c93-b7d8-793d7589a3ec', '15238ef6-af58-55b1-8232-aeefd96ea0db', '1ddb9ae6-d185-5f1b-a48f-a69a19c2fde2', 'Bail d''établissement – lot 102 – Lyon.pdf', 'orpea/immobilier/bail-lot-102.pdf', 'bail', 2, 28789),
  ('7271604a-fad4-5d9c-9a72-caaee557eaf2', '15238ef6-af58-55b1-8232-aeefd96ea0db', '1ddb9ae6-d185-5f1b-a48f-a69a19c2fde2', 'Bail d''établissement – lot 103 – Bordeaux.pdf', 'orpea/immobilier/bail-lot-103.pdf', 'bail', 2, 28947),
  ('f5f29d45-80c9-53ff-b3a5-fab1e9fee2f1', '15238ef6-af58-55b1-8232-aeefd96ea0db', '1ddb9ae6-d185-5f1b-a48f-a69a19c2fde2', 'Bail d''établissement – lot 104 – Nice.pdf', 'orpea/immobilier/bail-lot-104.pdf', 'bail', 2, 28789),
  ('690a84f1-42df-58ed-839c-bbee3a9101c7', '15238ef6-af58-55b1-8232-aeefd96ea0db', '75b03862-1cec-5780-9a4d-82df693878aa', 'Contrat de prêt – Banque Sequana.pdf', 'orpea/financements/contrat-pret-sequana.pdf', 'contrat_de_pret', 1, 27150),
  ('728ab87c-cc42-5699-b7cc-8050066e19a0', '15238ef6-af58-55b1-8232-aeefd96ea0db', '75b03862-1cec-5780-9a4d-82df693878aa', 'Contrat de prêt – Caisse Atlantique de Crédit.pdf', 'orpea/financements/contrat-pret-caisse-atlantique.pdf', 'contrat_de_pret', 1, 26754),
  ('b7e139df-ab22-5fde-a2e8-67a211f8e6cf', '15238ef6-af58-55b1-8232-aeefd96ea0db', '75b03862-1cec-5780-9a4d-82df693878aa', 'Tableau d''amortissement – Banque Sequana (scan).pdf', 'orpea/financements/tableau-amortissement-sequana.pdf', 'tableau_amortissement', 3, 195639),
  ('f0080cc3-b676-5cac-b565-29a0edfe93f8', '15238ef6-af58-55b1-8232-aeefd96ea0db', '8b7d12cd-1523-5977-b8e5-37dd68dd3515', 'Déclaration de créance – Banque Sequana.pdf', 'orpea/passif/declaration-sequana.pdf', 'declaration_de_creance', 1, 25931),
  ('5a3603ec-488c-5d06-87fa-aaa560072760', '15238ef6-af58-55b1-8232-aeefd96ea0db', '8b7d12cd-1523-5977-b8e5-37dd68dd3515', 'État du passif – extrait au 30-06-2023.pdf', 'orpea/passif/etat-du-passif.pdf', 'etat_du_passif', 1, 27417),
  ('49659506-d909-51db-9fb4-0f9231644151', '15238ef6-af58-55b1-8232-aeefd96ea0db', '2e682b9e-ca69-5b37-84f2-3a4c69f38498', 'Compte rendu – réunion périmètre immobilier (12-05-2023).pdf', 'orpea/reunions/compte-rendu-2023-05-12.pdf', 'compte_rendu', 1, 26286);

insert into creances (id, dossier_id, creancier, nature, montant_declare, date_declaration, document_id) values
  ('01d55c99-99ae-5473-a06e-c2516fa55a9c', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'URSSAF Nord-Pas-de-Calais', 'privilegiee', 1284516.40, '2022-09-22', '837150de-b628-5750-af47-fa9371669f64'),
  ('de01402f-3570-54c9-9970-21a9bf55ffbf', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'URSSAF Nord-Pas-de-Calais', 'chirographaire', 96233.15, '2022-10-14', '0d8d6396-a36c-5eeb-9261-7034ecf2d9e2'),
  ('b01cc8b1-b99f-5ca0-960c-05daf259ac3b', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'SCI Les Arcades du Nord', 'chirographaire', 412870.00, '2022-08-30', '7fe24ada-b018-5764-9cf1-7a0d15f23085'),
  ('91a39bda-b0ad-5268-9530-b3255792148e', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'Textiles Moreau-Lambert SAS', 'chirographaire', 2361045.90, '2022-09-05', '27e2e80e-f3c9-5c05-bb63-1d317d5aec34'),
  ('263f78d6-106e-57bc-8deb-a83aa0f14d0d', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'Banque Lys & Deûle', 'nantie', 7971313.65, '2022-09-12', 'ac720959-1aeb-59ff-838a-83091a8e8196'),
  ('61903f11-8bc6-5048-9217-155dbb17f926', '1d793e43-32df-523c-9975-e3259c9e506e', 'URSSAF Rhône-Alpes', 'privilegiee', 742118.60, '2023-03-02', 'b5f6592d-d1b9-517a-accb-634ff666348c'),
  ('a5c43356-9cf0-5181-934c-de0e6b5f8fed', '1d793e43-32df-523c-9975-e3259c9e506e', 'Montagne Équipement Import SAS', 'chirographaire', 1908334.00, '2023-03-15', 'cd06f240-0fc9-5405-a1c4-213428d437a6'),
  ('6e1b19ea-8243-5acf-b529-7568062da7a9', '1d793e43-32df-523c-9975-e3259c9e506e', 'SCI Parc des Alpes Commerce', 'chirographaire', 286450.00, '2023-03-20', '79bc91fd-99c9-519b-9e36-210b4ceaf345'),
  ('874a4ba5-0504-5d23-8f43-08a6408f6cb0', '15238ef6-af58-55b1-8232-aeefd96ea0db', 'Banque Sequana', 'privilegiee', 45245377.45, '2023-04-21', 'f0080cc3-b676-5cac-b565-29a0edfe93f8');

insert into baux (id, dossier_id, lot, adresse, bailleur, preneur, sous_locataire, loyer_annuel_ht, date_effet, document_id) values
  ('d3b11dfa-c722-562f-a6d1-c1caf42039c4', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', '3', 'centre commercial Les Arcades du Nord, 12 rue Nationale, 59000 Lille', 'SCI Les Arcades du Nord', 'ACIAM SAS', null, 186000, '2020-09-01', 'bb99ea7a-3965-5452-8f76-bb91bd5e0031'),
  ('b5d7482e-afba-5907-ba8e-f67d5d669cc8', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', '7', 'galerie des Arcades, 41 Grande Rue, 59100 Roubaix', 'SCI Les Arcades du Nord', 'ACIAM SAS', 'Optique Lumière SARL', 142500, '2020-09-01', '5183b46d-fabf-56ae-8cea-fe9218fb85eb'),
  ('f1e6cb68-7037-5a95-b294-353c5ce770ee', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', '12', 'centre commercial Les Arcades du Nord, 8 place d''Armes, 59300 Valenciennes', 'SCI Les Arcades du Nord', 'ACIAM SAS', null, 98400, '2020-09-01', 'd5ce8cad-e4e4-5343-a29e-66581b36e65c'),
  ('fe62eae6-09be-53d9-80f0-0ad9e1231d74', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', '15', '14 rue des Trois-Cailloux, 80000 Amiens', 'Foncière Picarde de Commerce SAS', 'ACIAM SAS', 'Fleurs & Saisons SAS', 121200, '2020-10-01', 'b361241f-bcf0-5cb2-bda9-055a3c066d44'),
  ('f62bc990-95c0-5b5c-8b7e-5bdf07c094a0', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', '21', '27 rue Ernestale, 62000 Arras', 'Indivision Delcourt-Ravel', 'ACIAM SAS', null, 76800, '2020-10-01', '49f8a1df-5c0b-52cf-b19b-efc40ecb2251'),
  ('3357aa63-be3f-56a6-b24d-0269d0261dfe', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', '28', '5 boulevard Alexandre-III, 59140 Dunkerque', 'Foncière Picarde de Commerce SAS', 'ACIAM SAS', 'Cordonnerie Express du Littoral SARL', 109800, '2020-11-01', 'f5306a72-d027-57a9-ba76-0dd92f85340e'),
  ('26c5548b-ae38-5493-8a52-d05712dc3ecb', '15238ef6-af58-55b1-8232-aeefd96ea0db', '101', 'Résidence Les Tilleuls, 18 avenue Paul-Doumer, 92500 Rueil-Malmaison', 'SCI Santé Patrimoine Ouest', 'ORPEA SA', 'Clinique de Soins de Suite Les Tilleuls SAS', 1240000, '2015-01-01', '2bb38c4c-4a46-56ba-b45c-96f9ff62185a'),
  ('4914bcad-b419-5423-a752-233b268a307c', '15238ef6-af58-55b1-8232-aeefd96ea0db', '102', 'Résidence Le Clos Fleuri, 7 rue Pierre-Corneille, 69006 Lyon', 'Foncière Médicis Santé SA', 'ORPEA SA', null, 965000, '2016-07-01', '92bb72b3-a699-5c93-b7d8-793d7589a3ec'),
  ('30347f36-ee36-558d-a7ff-23a8ca916f54', '15238ef6-af58-55b1-8232-aeefd96ea0db', '103', 'Résidence Les Vignes, 52 cours de Verdun, 33000 Bordeaux', 'SCI Santé Patrimoine Ouest', 'ORPEA SA', 'Restauration Collective Atlantique SAS', 1080000, '2017-04-01', '7271604a-fad4-5d9c-9a72-caaee557eaf2'),
  ('803b0e16-d340-5bc4-9ef9-c75c4cfdd1bf', '15238ef6-af58-55b1-8232-aeefd96ea0db', '104', 'Résidence Bellevue, 3 boulevard de Cimiez, 06000 Nice', 'OPCI Silver Immo', 'ORPEA SA', null, 1410000, '2018-10-01', 'f5f29d45-80c9-53ff-b3a5-fab1e9fee2f1');

insert into avenants_bail (id, bail_id, date_effet, ancien_loyer_annuel_ht, nouveau_loyer_annuel_ht, document_id) values
  ('e6132815-fd0d-5ce2-b39f-661b60811f43', 'f1e6cb68-7037-5a95-b294-353c5ce770ee', '2021-04-01', 98400, 84000, 'a679994f-b105-5c4c-ab5e-e59c165dbff7');

insert into prets (id, dossier_id, banque, montant_initial, taux_annuel, duree_mois, date_debut, date_fin, echeance, periodicite, document_id) values
  ('f19a771c-e1ae-5679-9663-393d6ede22ce', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'Banque Lys & Deûle', 12000000, 2.40, 60, '2020-10-15', '2025-10-15', 638515.88, 'trimestrielle', '258d6bf3-6d61-56a6-8458-a6540f3a7d1a'),
  ('ede01796-2374-5b4e-9605-cb332a4bdaa1', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'Banque Ferrand-Vallier', 4500000, 3.10, 48, '2021-02-01', '2025-02-01', 99803.48, 'mensuelle', 'fe6d4b0f-ffc6-5072-b2ed-e4a44b772862'),
  ('f39dfd93-630b-5e17-8391-51ef95bd7634', '15238ef6-af58-55b1-8232-aeefd96ea0db', 'Banque Sequana', 85000000, 3.25, 84, '2019-06-30', '2026-06-30', 3406371.79, 'trimestrielle', '690a84f1-42df-58ed-839c-bbee3a9101c7'),
  ('efe6c78d-86a8-528f-b82e-3837a07640b9', '15238ef6-af58-55b1-8232-aeefd96ea0db', 'Caisse Atlantique de Crédit', 40000000, 2.90, 60, '2021-01-15', '2026-01-15', 716971.47, 'mensuelle', '728ab87c-cc42-5699-b7cc-8050066e19a0');

insert into reunions (etude_id, dossier_id, sujet, debut, fin, lien, created_by) values
  ('249dbf92-042c-5a49-8664-fca54724a873', '4274823c-1c6e-5c9d-8ee2-42fd15d554fa', 'Point avec le liquidateur sur les baux', date_trunc('week', now() at time zone 'Europe/Paris') at time zone 'Europe/Paris' + interval '1 day 9 hours', date_trunc('week', now() at time zone 'Europe/Paris') at time zone 'Europe/Paris' + interval '1 day 10 hours', null, 'e5070272-2e85-5ccc-94bc-c9d4981495a5'),
  ('249dbf92-042c-5a49-8664-fca54724a873', '1d793e43-32df-523c-9975-e3259c9e506e', 'Suivi de l''exécution du plan de cession', date_trunc('week', now() at time zone 'Europe/Paris') at time zone 'Europe/Paris' + interval '2 days 14 hours', date_trunc('week', now() at time zone 'Europe/Paris') at time zone 'Europe/Paris' + interval '2 days 15 hours 30 minutes', null, 'e5070272-2e85-5ccc-94bc-c9d4981495a5'),
  ('ad8a238b-95db-5053-a59f-724b41ecbe73', '15238ef6-af58-55b1-8232-aeefd96ea0db', 'Réunion avec le bailleur du lot 103', date_trunc('week', now() at time zone 'Europe/Paris') at time zone 'Europe/Paris' + interval '3 days 11 hours', date_trunc('week', now() at time zone 'Europe/Paris') at time zone 'Europe/Paris' + interval '3 days 12 hours', null, '65a3dceb-dba6-58c6-81c2-a3301c8d1167');
