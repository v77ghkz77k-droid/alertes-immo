import unittest
from criteres import evaluer

class TestCriteres(unittest.TestCase):
    def fiche(self,prix='1 050',m='18',p=2,etage='Étage 2',trajet='À 10 minutes à pied du métro Jourdain.',cp='75010'):
        return evaluer(f"Appartement à louer {p} pièces • {m} m<sup>2</sup> • Paris • {prix} € /mois Charges comprises {etage} L’avis de l’agent {trajet}",cp)

    def test_limites(self):
        self.assertTrue(self.fiche()[0].startswith('⭐'))
        self.assertTrue(self.fiche(p=1)[1])
        self.assertIsNone(self.fiche(prix='1 050,01'))
        self.assertIsNone(self.fiche(m='17,99'))
        self.assertIsNone(self.fiche(p=3))

    def test_jardin(self):
        self.assertIsNone(self.fiche(etage='rez-de-chaussée'))
        self.assertIsNone(self.fiche(etage='RDC sans jardin'))
        self.assertTrue(self.fiche(etage='RDC avec jardin')[1])
        self.assertFalse(self.fiche(etage='')[1])

    def test_metro(self):
        self.assertTrue(self.fiche(trajet='Métro Jourdain')[1])
        self.assertFalse(self.fiche(trajet='Métro Jourdain à 11 min à pied')[1])
        self.assertFalse(self.fiche(cp='75017')[1])
        self.assertTrue(self.fiche(cp='75017',trajet='Métro La Fourche à 9 min de marche')[1])
        self.assertFalse(self.fiche(trajet='Métro Nation à 5 min à pied')[0].startswith('⭐'))

    def test_trajet_inconnu(self):
        for cp in ('75003','75010','75011','75019','75020','93260'):
            label,ok=self.fiche(cp=cp,trajet='Calme et lumineux.')
            self.assertTrue(ok)
            self.assertTrue(label.startswith('🔎'))
        for cp in ('75008','75009','75017','75018'):
            self.assertFalse(self.fiche(cp=cp,trajet='Métro La Fourche')[1])
        self.assertFalse(self.fiche(trajet='À plus de 10 min à pied du métro')[1])
        self.assertFalse(self.fiche(trajet='15 minutes du métro')[1])
        self.assertFalse(self.fiche(trajet='Métro Jourdain')[0].startswith('⭐'))

    def test_analyse_sans_metro(self):
        from unittest.mock import patch
        from veille import analyser
        page='<title>Location studio Paris 11ème</title><body>Appartement 23 m² 980 € CC au 2e étage.</body>'
        with patch('veille.charger',return_value=page):
            label,ok,profil=analyser(('https://agence.fr/123',('multi','location')))
        self.assertTrue(ok)
        self.assertEqual(profil['prix'],98000)
        self.assertIn('à vérifier',label)

    def test_terminus(self):
        self.assertTrue(self.fiche(trajet='Métro Mairie des Lilas à 10 min à pied')[0].startswith('⭐'))
        self.assertFalse(self.fiche(trajet='Métro Serge Gainsbourg ligne 11 à 5 min à pied')[1])
        self.assertFalse(self.fiche(trajet='Métro ligne 11 à 5 min à pied')[0].startswith('⭐'))

    def test_guy_hoquet(self):
        from veille import guy_hoquet
        url='https://www.guy-hoquet.com/agence/paris-20/location/appartement-1-pieces-paris-75019-GT01-23'
        self.assertEqual(guy_hoquet('<loc>'+url+'</loc>'),{url:'75019'})
        self.assertFalse(guy_hoquet('<loc>'+url.replace('75019','93100')+'</loc>'))
        page='Retour aux résultats Appartement 1 pièce 980 € /mois Charges comprises Caractéristiques du bien Surface 18,5 m² Pièces 1 Description du bien 2e étage. Métro Jourdain à 6 min à pied.'
        self.assertTrue(evaluer(page,'75019')[0].startswith('⭐'))
        self.assertIsNone(evaluer(page.replace('18,5','17,9'),'75019'))
