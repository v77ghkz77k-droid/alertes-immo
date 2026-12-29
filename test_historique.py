import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from historique import Historique, plateforme, identique
from veille import analyser

A='https://agence.fr/123'
B='https://www.seloger.com/456'
texte="""A deux pas du metro Jourdain, dans une jolie cour pavée très calme avec gardienne,
ce studio traversant offre une cuisine aménagée indépendante, un séjour lumineux avec balcon
filant et une salle de bains carrelée avec baignoire et placards intégrés."""

def exemple(desc=texte, prix=980, etage=2, photo=''):
    page=f'''<title>Location studio Paris 19ème</title>
    <meta property="og:description" content="{desc}">
    <meta property="og:image" content="{photo}">
    <body>Appartement 23,5 m² {prix} € / mois (charges comprises) au {etage}e étage.
    Métro Jourdain à 6 minutes à pied.</body>'''
    with patch('veille.charger',return_value=page):
        return analyser((A,('multi','location')))[2]

class TestHistorique(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'etat.json'
        self.messages=[]

    def traiter(self,url,**kwargs):
        return Historique(self.path).traiter(url,'annonce',exemple(**kwargs),self.messages.append)

    def test_republication_et_baisse(self):
        self.assertTrue(self.traiter(A))
        self.assertFalse(self.traiter(B))
        self.assertFalse(self.traiter(A))
        self.assertTrue(self.traiter(B,prix=950))
        self.assertFalse(self.traiter(A,prix=980))
        self.assertFalse(self.traiter(A,prix=950))
        self.assertEqual(len(self.messages),2)
        self.assertIn('Baisse',self.messages[1])
        self.assertTrue(plateforme(B))
        self.assertFalse(plateforme(A))

    def test_doute(self):
        self.assertTrue(self.traiter(A))
        self.assertTrue(self.traiter(B,desc='Une autre annonce'))
        self.assertFalse(identique(exemple(),exemple(etage=3)))
        self.assertFalse(identique(exemple('12 rue des lilas, '+texte),exemple('10 rue des lilas, '+texte)))

    def test_photo(self):
        image='https://photos.fr/biens/123.jpg'
        self.assertTrue(identique(exemple(photo=image),exemple('Métro Jourdain. Entrée avec balcon',photo=image)))

    def test_migration(self):
        self.path.write_text(json.dumps([A]))
        self.assertFalse(self.traiter(A))
        self.assertFalse(self.traiter(B))
        self.assertTrue(self.traiter(A,prix=900))

    def test_echec_envoi(self):
        def erreur(msg):
            raise OSError()
        with self.assertRaises(OSError):
            Historique(self.path).traiter(A,'test',exemple(),erreur)
        self.assertTrue(self.traiter(A))
