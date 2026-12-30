# Alertes sur iPhone

1. Installe Telegram, autorise ses notifications et ouvre [@BotFather](https://t.me/BotFather). Envoie `/newbot`, choisis un nom puis un identifiant qui finit par bot. Garde le jeton secret.
2. Sur le Mac, double-clique sur **Demarrer.command**. Colle le jeton dans le Terminal puis valide. Il reste masqué. Ne le partage jamais dans une conversation.
3. Sur l’iPhone, ouvre le nouveau bot, touche Démarrer et envoie-lui le code affiché par le Mac. Valide sur le Mac. Attends la notification de démarrage.
4. Laisse le Mac éveillé, connecté et le Terminal ouvert. Pour arrêter, tape Ctrl+C. Relance après un redémarrage. La veille ne rattrape pas les annonces disparues pendant une interruption.

Le robot conserve les URL et le loyer minimum de chaque bien reconnu dans ~/.veille-orpi-lily.json sur chaque appareil. Les anciennes URL sont reprises sans nouvelle alerte. Leur prix de référence est celui de la première relecture. Sur Mac, le jeton reste en mémoire pendant la session. Utilise un bot personnel dédié.

## Couverture

Le mode Telegram vise un passage toutes les cinq minutes sur 10 pages Orpi et les 45 pages de connecteurs.csv. Le robot lit la première page et jusqu’à trois fiches par hôte et par passage. Les nouvelles URL passent avant le stock initial. Une fiche non envoyée peut être relue après une heure. Le cache est remis à zéro au redémarrage. Un cycle lent peut décaler le suivant. Les limites des sites restent prioritaires. La veille ne garantit ni exhaustivité ni avance sur les plateformes.

La veille utilise seulement les liens HTML reconnus. Une page accessible peut être vide, nécessiter JavaScript ou avoir changé de format. Les six sites locaux Century 21 et Nestenn restent expérimentaux. La consultation automatique de [Guy Hoquet](https://www.guy-hoquet.com/conditions-generales-utilisation) est désactivée en raison des CGU. ERA a bloqué la page examinée. Laforêt, Stéphane Plaza, Sixième Avenue, 20ème Appart et les plateformes ne sont pas actifs.

## Suivi et reprise

- Double-cliquer sur Apercu.command pour un cycle sans Telegram. Les fichiers de suivi sont remplacés à chaque passage. Ne pas lancer deux veilles simultanées.
- couverture.csv indique les liens candidats par page avant lecture détaillée. Un zéro peut aussi refléter un format non reconnu.
- en-attente.txt contient les URL à traiter lors des passages suivants si elles restent visibles. a-verifier.txt contient les résultats incertains après lecture.
- audit.csv recense les liens candidats par hôte. qualification.csv contient des contrôles exploratoires, avec une ligne par site examiné. Le statut lu indique uniquement la lecture de la page. La recherche de mots dans les mentions légales ne garantit aucune autorisation. Vérifier les CGU avant tout ajout. Les scripts sources.py et qualifier.py relancent ces contrôles réseau manuels et remplacent les rapports. Ils ne modifient pas connecteurs.csv.
- Pour reprendre le projet, décompresser l’archive dans un dossier indépendant et lancer `python3 -B -m unittest`. Python 3.9 ou plus récent suffit. Aucun jeton ni historique Telegram dans l’archive.
- Restent à réaliser le calcul des itinéraires, la déduplication entre sites, le suivi des prix, le démarrage automatique et l’hébergement permanent. Mac éteint, aucune surveillance locale.

## Critères

La veille Elle recherche dans Paris 3, 10, 11, 19, 20 et Les Lilas, ainsi que dans les 8ᵉ, 9ᵉ, 17ᵉ et 18ᵉ uniquement près des métros Place de Clichy ou La Fourche.

- Studio ou deux-pièces, vide ou meublé, dès 18 m² et jusqu’à 1 050 € charges comprises.
- Rez-de-chaussée accepté uniquement avec jardin.
- Quand la durée manque, les offres admissibles à Paris 3, 10, 11, 19, 20 et aux Lilas sont envoyées avec la mention « 🔎 Trajet métro à vérifier ». Un trajet identifié au-delà de 10 minutes reste sans alerte. Pour Place de Clichy et La Fourche, la marche de 10 minutes maximum doit toujours être indiquée. Aucun calcul d’itinéraire indépendant. Les favoris ⭐ ligne 11, de Châtelet à Mairie des Lilas incluse, passent en premier à chaque cycle dans les secteurs choisis.
- Le fichier a-verifier.txt est remplacé à chaque passage. Il regroupe les fiches ambiguës, y compris les trajets hors limite. Les formulations non reconnues peuvent causer des erreurs.

 Un site indisponible ou une modification des pages peut faire manquer des annonces. Pour un aperçu sans envoi, exécute `python3 veille.py` dans ce dossier.

L’annuaire ne branche pas automatiquement les agences à la veille. Les établissements proviennent de [l’API Recherche d’entreprises](https://recherche-entreprises.api.gouv.fr/) par code postal et activité principale de l’entreprise 68.31Z. Certaines agences relevant d’autres activités, notamment la gestion, ou des établissements non diffusés peuvent manquer. Les sites sont extraits séparément des données © [contributeurs OpenStreetMap](https://www.openstreetmap.org/copyright) sous ODbL, avec les limites communales de geo.api.gouv.fr. Les deux fichiers ne s’additionnent pas.

## Republications et baisses de prix

Les fiches retenues restent éligibles à une relecture après une heure, selon la file d’attente. Seul un loyer inférieur au minimum connu déclenche une nouvelle alerte pour un bien identifié. Le robot privilégie les liens directs lors d’un même passage. Il utilise le secteur, les pièces, la surface, l’étage, la description, l’adresse, le métro et la référence de la photo principale quand ils sont disponibles. Il ne télécharge pas les images. Les rapprochements restent approximatifs. Une annonce ambiguë peut donc être signalée deux fois. Les plateformes comme SeLoger et Jinka ne sont pas interrogées.

Pour mettre à jour un service déjà installé, lancer dans le dépôt du Pi les commandes suivantes.

```sh
git pull --ff-only && python3 -B -m unittest && systemctl --user restart alertes-immo
systemctl --user is-active alertes-immo
```
