import unittest
from unittest.mock import patch
from sources import Acces, extraire, catalogue, FORMATS
from criteres import detail
from veille import lot

class Tests(unittest.TestCase):
    def test_catalogue(self):
        rows=list(catalogue())
        self.assertGreaterEqual(len(rows),45)
        self.assertEqual(len(set(u for _,u in rows)),len(rows))
        for mode,u in rows:
            self.assertIn(mode,FORMATS)
            self.assertNotIn('guy-hoquet',u)

    def test_liens(self):
        base='https://fr.foncia.com/location/paris-75/appartement'
        path='/location/paris-75020/appartement/331713461.htm'
        page='<a href="'+path+'">2 pièces</a>'
        self.assertEqual(len(extraire(base,page+page,'foncia')),1)
        for autre in (page.replace('2 pièces','3 pièces'),page.replace('75020','75016'),page.replace(path,'https://autre.fr'+path)):
            self.assertFalse(extraire(base,autre,'foncia'))

    def test_fiche(self):
        page='<title>Location studio Paris 11ème</title><body>Appartement 23,5 m² 1 050 € / mois (charges comprises) au 2e étage. Métro Jourdain à 6 minutes à pied.</body>'
        self.assertTrue(detail(page)[0].startswith('⭐'))
        self.assertIsNone(detail(page.replace('1 050','1 051')))
        self.assertIsNone(detail(page.replace('11ème','12ème')))
        self.assertFalse(detail(page.replace('charges comprises','hors charges'))[1])
        self.assertFalse(detail(page.replace('11ème',''))[1])
        self.assertIsNone(detail(page.replace('Location','Vente')))

    def test_rotation(self):
        urls={'https://site.fr/'+str(i):i for i in range(7)}
        l=list(lot(urls,{},set(),0))
        self.assertEqual(len(l),3)
        cache={u:(0,None) for u,c in l}
        self.assertEqual(list(lot(urls,cache,set(),300))[0][1],3)

    def test_robots(self):
        with patch('sources.lire',return_value='User-agent: *\nDisallow: /prive') as lire:
            with self.assertRaises(ValueError):
                Acces().get('https://site.fr/prive/annonce')
            lire.assert_called_once_with('https://site.fr/robots.txt')
