"""Central Line phased registration and explicit junction selection."""
from unittest import TestCase
from analysis.catalog import Catalog
from analysis.routes import trace
CF, CA, CE = 'jr:JRC-CHUO', 'jr:JRC-002', 'jr:JRC-001'
DAY='2026-12-14'
def st(i):return f'jr:JRS-{i:06}'
class ChuoTest(TestCase):
 @classmethod
 def setUpClass(cls):cls.cat=Catalog()
 def test_phase1_existing_identifiers(self):
  result=trace(self.cat,'jr-central',DAY,st(76),st(74),[CF])
  self.assertEqual([s['station_id'] for s in result['stations']],[st(76),st(74)])
  for i in [76,74]:
   names=[r for r in self.cat.query('jr-central',DAY,st(i))['records'] if r['attribute']=='name']
   self.assertEqual(len(names),1)
 def test_ambiguous_or_explicit_junction(self):
  args=self.cat,'jr-central',DAY,st(10),st(74),[CE,CA,CF]
  self.assertEqual(trace(*args)['status'],'ambiguous')
  result=trace(*args,[st(1),st(76)])
  self.assertEqual(result['status'],'matched')
  self.assertEqual(result['repeated_stations'],[st(74)])
  self.assertTrue(result['fare_review_required'])
  self.assertEqual(trace(*args,[st(1),st(69)])['status'],'no_data')
  with self.assertRaises(ValueError):trace(*args,[st(76)])
 def test_phase2_kozoji_and_external_links(self):
  result=trace(self.cat,'jr-central',DAY,st(74),st(120),[CF])
  self.assertEqual([s['name'] for s in result['stations']], '金山 鶴舞 千種 大曽根 新守山 勝川 春日井 神領 高蔵寺'.split())
  self.assertEqual(self.cat.records['JRC-CF-120-JOINT']['source_id'],'S051')
  self.assertEqual(self.cat.records['JRC-CF-117-WALK']['value'],500)
  self.assertEqual(trace(self.cat,'jr-central',DAY,st(76),'aikan:okazaki',[CF,'aikan:main'])['status'],'no_data')
 def test_phase3_tajimi_boundary_and_kanayama_route(self):
  result=trace(self.cat,'jr-central',DAY,st(76),st(123),[CF])
  self.assertEqual(len(result['stations']),13)
  self.assertEqual(result['stations'][-1]['name'],'多治見')
  result=trace(self.cat,'jr-central',DAY,st(10),st(123),[CE,CA,CF],[st(1),st(74)])
  self.assertEqual(result['junctions'],[st(1),st(74)])
  self.assertFalse(result['repeated_stations'])
  area=self.cat.records['JRC-CF-BF-AREA']
  self.assertEqual(area['conditions']['to'],st(123))
 def test_phase4_nakatsugawa_and_ic(self):
  result=trace(self.cat,'jr-central',DAY,st(76),st(130),[CF])
  self.assertEqual(len(result['stations']),20)
  self.assertEqual(result['stations'][-1]['name'],'中津川')
  self.assertEqual(self.cat.records['JRC-CF-130-STATION-NUMBER']['value'],'CF19')
  self.assertEqual(self.cat.records['JRC-CF-IC-AREA']['conditions']['to'],st(130))
  self.assertIs(self.cat.records['JRC-CF-IC-NORTH']['value'],False)
 def test_phase5_kiso_and_numbering_limit(self):
  result=trace(self.cat,'jr-central',DAY,st(130),st(141),[CF])
  self.assertEqual([s['name'] for s in result['stations']], '中津川 落合川 坂下 田立 南木曽 十二兼 野尻 大桑 須原 倉本 上松 木曽福島'.split())
  self.assertEqual(self.cat.records['JRC-CF-131-NUMBERING-STATUS']['value'],'not_shown')
  for day,expected in [('2026-12-24',False),('2026-12-25',True),('2027-01-05',True),('2027-01-06',False)]:
   rows=self.cat.query('jr-central',day,'jr:RULE-SHINANO')['records']
   self.assertEqual(any(r['attribute']=='seat_restriction' for r in rows),expected)
 def test_phase6_all_stations_and_east_boundary(self):
  result=trace(self.cat,'jr-central',DAY,st(76),st(150),[CF])
  ids=[s['station_id'] for s in result['stations']]
  self.assertEqual(ids,[st(76),st(74),*map(st,range(113,151))])
  self.assertEqual(len(set(ids)),40)
  self.assertEqual(self.cat.records['JRC-CF-150-BOUNDARY']['value'],'jr-east')
  self.assertEqual(self.cat.records['JRC-CF-150-CO61']['conditions']['route_id'],'jr:JRE-CHUO')
  self.assertEqual(trace(self.cat,'jr-central',DAY,st(76),'jr:JRE-MATSUMOTO',[CF,'jr:JRE-SHINONOI'])['status'],'no_data')
