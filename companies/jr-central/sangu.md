# 参宮線の登録記録

確認日：2026-12-22。JR東海、多気〜鳥羽。基準コミット `2dca87b28d5c8953fb21d4448107de56431e3a5d`（確認済み1,406件、未検証455件、出典133件、76試験）。路線ID `jr:JRC-SANGU` は紀勢本線の接続先を継承。

| 順序 | 駅名 | 永続ID |
| ---: | --- | --- |
| 1 | 多気 | `jr:JRS-000199` |
| 2 | 外城田 | `jr:JRS-000231` |
| 3 | 田丸 | `jr:JRS-000232` |
| 4 | 宮川 | `jr:JRS-000233` |
| 5 | 山田上口 | `jr:JRS-000234` |
| 6 | 伊勢市 | `jr:JRS-000235` |
| 7 | 五十鈴ケ丘 | `jr:JRS-000236` |
| 8 | 二見浦 | `jr:JRS-000237` |
| 9 | 松下 | `jr:JRS-000238` |
| 10 | 鳥羽 | `jr:JRS-000239` |

多気の既存ID・同日駅名を再利用。9駅を新規登録。参宮線固有番号は公式図で表示されない。五十鈴ケ丘の表記はS014に従う。営業キロ29.1km、両端込み旅客駅数10（統計上の所属駅数と区別）。多気で紀勢本線への逆接続を追加し、相互接続に更新。近鉄線への接続表示はあるが、相手側ID・具体的乗換条件未確認のため保留。

## 原典

- S014 [JR東海 鉄道路線図](https://railway.jr-central.co.jp/route-map/_pdf/numbering.pdf) 2025.10版 p.1 参宮線の名称・駅順・多気接続。既存資料を再利用。
- S015 [JR東海 営業エリア](https://company.jr-central.co.jp/company/area/) 線区別営業キロ 参宮線。

## 検証

```sh
python3 -m analysis validate
python3 -m unittest discover -s tests -q
python3 -m analysis trace --operator jr-central --on 2026-12-22 --from jr:JRS-000199 --to jr:JRS-000239 --via jr:JRC-SANGU
python3 -m analysis trace --operator jr-central --on 2026-12-22 --from jr:JRS-000108 --to jr:JRS-000239 --via jr:JRC-KISEI --via jr:JRC-SANGU
```

確認済み35件追加（累計1,441件）、未検証455件・出典133件維持、全79試験成功。亀山〜鳥羽19駅の駅順照会は多気を一度だけ通る。運行・実際の乗換可否を保証しない。

## 未解決事項・次回

駅別キロ程、IC、運賃、発車時刻・乗換条件などは未登録。次回は名松線の松阪起点から8駅程度を公式図で確定する。既存ID松阪 `jr:JRS-000197`、名松線 `jr:JRC-MEISHO` を再利用。
