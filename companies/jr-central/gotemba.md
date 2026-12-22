# 御殿場線の登録記録

確認日：2026-12-22。基準コミット `b6866d56413c9286249163a77bc62eaec08f38f7`（確認済み1,492件・未検証455件・出典133件・84試験）。路線ID `jr:JRC-GOTEMBA` は沼津の旧接続先を継承。

## 第1区間

| 順序 | 駅名 | 永続ID | 駅番号 |
| ---: | --- | --- | --- |
| 1 | 国府津 | `jr:JRS-000254` | CB00 |
| 2 | 下曽我 | `jr:JRS-000255` | CB01 |
| 3 | 上大井 | `jr:JRS-000256` | CB02 |
| 4 | 相模金子 | `jr:JRS-000257` | CB03 |
| 5 | 松田 | `jr:JRS-000258` | CB04 |
| 6 | 東山北 | `jr:JRS-000259` | CB05 |
| 7 | 山北 | `jr:JRS-000260` | CB06 |
| 8 | 谷峨 | `jr:JRS-000261` | CB07 |
| 9 | 駿河小山 | `jr:JRS-000262` | CB08 |
| 10 | 足柄 | `jr:JRS-000263` | CB09 |

国府津から足柄まで新規10駅。60.2kmは国府津〜沼津の全線営業キロであり第1区間の距離ではない。国府津のJR東日本との境界を記録。松田の小田急線接続は公式図に表示されるが、別駅ID・乗換条件を未照合のため登録を保留する。

## 原典

- S014 [JR東海 鉄道路線図](https://railway.jr-central.co.jp/route-map/_pdf/numbering.pdf) 2025.10版 p.1 御殿場線。
- S015 [JR東海 営業エリア](https://company.jr-central.co.jp/company/area/) 線区別営業キロ 御殿場線。
- S134 [JR東日本 国府津駅](https://www.jreast.co.jp/estation/station/info.aspx?StationCd=665) 駅情報・駅番号JT14。

## 検証

```sh
python3 -m analysis validate
python3 -m unittest discover -s tests -q
python3 -m analysis trace --operator jr-central --on 2026-12-22 --from jr:JRS-000254 --to jr:JRS-000263 --via jr:JRC-GOTEMBA
```

確認済み35件追加（計1,527件）、未検証455件、出典134件、回帰87件合格。国府津〜足柄10駅の連続照会及び観測日以外の非適用を確認。運行・乗車可否の保証ではない。

## 未解決事項・次回

駅別キロ程、IC、運賃、時刻、乗換条件は未登録。次回は御殿場〜沼津の9駅を公式図で照合する。足柄と沼津（既存ID `jr:JRS-000012`）を再利用し、東海道本線との接続を検証する。同日駅順の有無を確認し、別日観測の事実は無断で延長しない。
