# 名松線の登録記録

確認日：2026-12-22。JR東海、松阪起点。基準コミット `84377ad552e6fa5ae6d37bf61bdcc0642bd4fa77`（確認済み1,441件、未検証455件、出典133件、79試験）。路線ID `jr:JRC-MEISHO` は紀勢本線の接続先を継承。

## 第1区間

| 順序 | 駅名 | 永続ID |
| ---: | --- | --- |
| 1 | 松阪 | `jr:JRS-000197` |
| 2 | 上ノ庄 | `jr:JRS-000240` |
| 3 | 権現前 | `jr:JRS-000241` |
| 4 | 伊勢八太 | `jr:JRS-000242` |
| 5 | 一志 | `jr:JRS-000243` |
| 6 | 井関 | `jr:JRS-000244` |
| 7 | 伊勢大井 | `jr:JRS-000245` |
| 8 | 伊勢川口 | `jr:JRS-000246` |

松阪の駅IDと同日駅名を再利用。新規7駅。名松線固有駅番号は公式図に表示されない。営業キロ43.5kmは松阪〜伊勢奥津の全線値で第1区間距離ではない。松阪の紀勢本線との逆接続を追加し相互接続にする。

## 原典

- S014 [JR東海 鉄道路線図](https://railway.jr-central.co.jp/route-map/_pdf/numbering.pdf) 2025.10版 p.1 名松線の名称・駅順・松阪接続。既存資料再利用。
- S015 [JR東海 営業エリア](https://company.jr-central.co.jp/company/area/) 線区別営業キロ 名松線。

## 検証

```sh
python3 -m analysis validate
python3 -m unittest discover -s tests -q
python3 -m analysis trace --operator jr-central --on 2026-12-22 --from jr:JRS-000197 --to jr:JRS-000246 --via jr:JRC-MEISHO
python3 -m analysis trace --operator jr-central --on 2026-12-22 --from jr:JRS-000108 --to jr:JRS-000246 --via jr:JRC-KISEI --via jr:JRC-MEISHO
```

確認済み28件追加（累計1,469件）、未検証455件・出典133件維持、全82試験合格。亀山〜伊勢川口15駅の駅順横断照会は松阪を一度だけ通る。運行や乗換可否を保証しない。

## 未解決事項・次回

駅別キロ程、IC、運賃、時刻、乗換条件は未登録。次回は関ノ宮〜伊勢奥津の7駅を候補に原典で確認する。
