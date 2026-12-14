"""Central Line phased registration and explicit junction selection."""
from unittest import TestCase
from analysis.catalog import Catalog
from analysis.routes import trace
CF, CA, CE = 'jr:JRC-CHUO', 'jr:JRC-002', 'jr:JRC-001'
CJ='jr:JRC-003'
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
 def test_eight_through_fares_and_eleven_splits(self):
  from analysis.fares import compare
  cases=[(76,123,680,[(120,680,0)]),(76,130,1340,[(123,1450,0)]),(76,141,2310,[(130,2330,0)]),(76,150,3080,[(130,3030,50)]),(10,123,1340,[(1,1210,130),(74,1290,50)]),(10,130,1980,[(1,2030,0),(74,2030,0)]),(10,150,3740,[(1,3750,0),(74,3770,0)]),(108,130,2310,[(76,2330,0)])]
  for a,b,total,splits in cases:
   with self.subTest(a=a,b=b):
    out=compare(self.cat,'jr-central',DAY,st(a),st(b),[st(s) for s,_,_ in splits])
    self.assertEqual(out['through']['amount_yen'],total)
    self.assertEqual([(s['amount_yen'],s['savings_yen']) for s in out['splits']],[(amount,saving) for _,amount,saving in splits])
    via=[CE,CA,CF] if a==10 else [CJ,CF] if a==108 else [CF]
    junctions=[st(1),st(74)] if a==10 else [st(76)] if a==108 else []
    path=trace(self.cat,'jr-central',DAY,st(a),st(b),via,junctions)
    self.assertEqual(path['status'],'matched');self.assertFalse(path['repeated_stations'])
    self.assertEqual(compare(self.cat,'jr-central',DAY,st(a),st(b),ticket='ic')['through']['status'],'no_data')
 def test_secondary_distances_are_excluded(self):
  from decimal import Decimal as D
  ids=[st(76),st(74),*map(st,range(113,151))]
  rows=[r for r in self.cat.records.values() if r['source_id']=='S128']
  self.assertEqual(len(rows),119)
  self.assertTrue(all(r['status']=='provisional' for r in rows))
  by={(r['subject_id'],r['attribute']):D(str(r['value'])) for r in rows}
  for a,b in zip(ids,ids[1:]):self.assertEqual(by[b,'section_origin_km']-by[a,'section_origin_km'],by[b,'previous_segment_km'])
  self.assertEqual(sum(by[i,'previous_segment_km'] for i in ids[1:]),D('174.8'))
  self.assertFalse(any(r['source_id']=='S128' for r in self.cat.query('jr-central',DAY)['records']))
 def test_observed_price_period_and_shinano_supplement(self):
  from analysis.fares import compare
  for day in ['2026-12-13','2026-12-15']:
   self.assertEqual(compare(self.cat,'jr-central',day,st(76),st(150))['through']['status'],'no_data')
  out=compare(self.cat,'jr-central',DAY,st(76),st(150))
  self.assertEqual(out['through']['amount_yen']+self.cat.records['JRC-CF-SHINANO-PRICE']['value'],5610)
  self.assertEqual(len(out['records']),1)
