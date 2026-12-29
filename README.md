# Alertes immobilières

Veille de locations à Paris et aux Lilas avec notifications Telegram. Python 3.9 ou plus récent, sans dépendance externe.

## Raspberry Pi

Depuis un terminal du Pi avec Git installé, exécuter les commandes suivantes.

```sh
git clone https://github.com/v77ghkz77k-droid/alertes-immo.git
cd alertes-immo
python3 -B -m unittest
python3 -B veille.py
```

La dernière commande lance un aperçu sans notification. Pour surveiller en continu, lancer `python3 -B veille.py --telegram` et suivre les indications du [guide](GUIDE.md). Saisir le jeton uniquement à l’invite masquée. Garder la session ouverte. Le démarrage automatique reste à configurer.

La veille utilise connecteurs.csv. Les fichiers de recensement agences.csv, sites.csv et annuaire.html restent locaux, tout comme les rapports et les secrets. Les outils de recensement et d’audit nécessitent des données supplémentaires pour fonctionner. Voir le guide pour les sources et les limites.
