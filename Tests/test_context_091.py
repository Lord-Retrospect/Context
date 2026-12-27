from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
APP=ROOT/'Source'/'App'

class Context091Acceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js=(APP/'app.js').read_text(encoding='utf-8')
        cls.server=(APP/'server.py').read_text(encoding='utf-8')
    def test_version_and_layer_catalogue(self):
        self.assertEqual((APP/'VERSION.txt').read_text().strip(),'0.9.1')
        group=self.js.split('const INFRA_GROUPS=',1)[1].split('const INFRA_KEYS=',1)[0]
        self.assertNotIn('energy-marine',group)
        self.assertIn("state.layerEnabled['energy-marine']=false",self.js)
    def test_route_colours_and_point_clusters(self):
        self.assertIn('function infrastructureLineColorExpression',self.js)
        self.assertIn("if(key==='comms-submarine-cables')return '#c8a64b'",self.js)
        self.assertIn("'#36bd73'",self.js)
        self.assertIn("'#ed9b42'",self.js)
        self.assertIn('cluster:true,clusterRadius:54,clusterMaxZoom:8',self.js)
        self.assertIn('getClusterExpansionZoom',self.js)
    def test_selectable_assets_and_details(self):
        self.assertIn('function bindInfrastructureClicks()',self.js)
        self.assertIn('infra-${k}-symbol',self.js)
        for label in ['Owner','Operator','Stored resource','Feedstock source','Connects','Length','Capacity','Licence']:
            self.assertIn("['"+label+"'",self.js)
    def test_source_queries(self):
        self.assertIn('"submarine"="yes"',self.server)
        self.assertIn('"seamark:type"="cable_submarine"',self.server)
        self.assertIn('"substance"~"^(gas|natural_gas)$"',self.server)
        self.assertIn('"telecom"="internet_exchange"',self.server)
        self.assertIn('"industrial"="port"',self.server)
        self.assertIn('"content"~"."',self.server)
        self.assertNotIn('"telecom"="exchange"',self.server)
        self.assertNotIn('"highway"="border_control"',self.server)

if __name__=='__main__':
    unittest.main()
