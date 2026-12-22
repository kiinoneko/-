# 太多線の登録記録

確認日：2026-12-22。対象：JR東海、多治見〜美濃太田。路線ID `jr:JRC-TAITA` は中央本線からの既存接続先IDを継承。基準コミット `b892b6dedc8bd1afa0e77d6d986c587cfdbec41c`（確認済み1,237、未検証455、出典131、試験63件）。

## 収録範囲

| 順序 | 駅名 | 永続ID |
| ---: | --- | --- |
| 1 | 多治見 | `jr:JRS-000123` |
| 2 | 小泉 | `jr:JRS-000186` |
| 3 | 根本 | `jr:JRS-000187` |
| 4 | 姫 | `jr:JRS-000188` |
| 5 | 下切 | `jr:JRS-000189` |
| 6 | 可児 | `jr:JRS-000190` |
| 7 | 美濃川合 | `jr:JRS-000191` |
| 8 | 美濃太田 | `jr:JRS-000157` |

多治見・美濃太田は既存IDを再利用。美濃太田の同日駅名レコードも再利用し、重複登録しない。駅番号は多治見CI07から美濃太田CI00（駅順の方向とは逆）。営業キロ17.8km、両端込み旅客駅数8（所属駅統計とは別）。両端の接続路線を往復の関係として登録。中央本線の駅順は12月14日の観測のため、12月22日の横断照会は未確認。

## 原典

- S132 [JR東海 太多線時刻表 多治見](https://railway.jr-central.co.jp/time-schedule/srch/_pdf/data/202603/taita_Tajimi_B_wh_d.pdf) p.1 停車駅のご案内、202603公開版。
- S014 [JR東海 鉄道路線図](https://railway.jr-central.co.jp/route-map/_pdf/numbering.pdf) 2025.10版 p.1 太多線の駅番号・中央本線と高山本線への接続。再照合。
- S015 [JR東海 営業エリア](https://company.jr-central.co.jp/company/area/) 線区別営業キロ。
- S130 [移動等円滑化取組報告書（鉄道駅）2024年度](https://company.jr-central.co.jp/_assets_company/_pdf/company/report/barrier-free/_pdf/2024-02.pdf) PDF p.6 美濃太田、p.7 多治見の路線名欄。

## 検証

```sh
python3 -m analysis validate
python3 -m unittest discover -s tests -q
python3 -m analysis trace --operator jr-central --on 2026-12-22 --from jr:JRS-000123 --to jr:JRS-000157 --via jr:JRC-TAITA
python3 -m analysis trace --operator jr-central --on 2026-12-22 --from jr:JRS-000123 --to jr:JRS-000082 --via jr:JRC-TAITA --via jr:JRC-TAKAYAMA
```

確認済み32件追加（計1,269件）、未検証455件は維持。出典132件、試験67件合格。美濃太田を一度だけ通る15駅の駅順を照合。運行や乗換可否を保証しない。別日の観測値を補完しない。

## 未解決事項・次回

駅別キロ程、IC適用・引去額、運賃、発車時刻・乗換条件、設備等は未登録。公式資料の適用日と該当箇所を確認してから補完する。次は紀勢本線の亀山から8〜10駅を候補とし、既存の亀山ID `jr:JRS-000108` を照合して再利用する。
