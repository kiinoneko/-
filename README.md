# JR交通情報基盤

上位の生成AIや人から、対象事業者・利用日・調査条件を受け取り、交通情報とその根拠を返す。情報を集め、適用期間と出典を検証し、改定前の情報も追跡できるように保つ。

最初の担当は [JR東海](companies/jr-central/README.md)。JR各社を同じリポジトリに追加し、私鉄・バス・船舶・航空との接続には名前空間付きIDを使う。[標準業務手順](OPERATIONS.md) と [引継書](HANDOVER.md) から再開できる。

## [関西本線の実証結果](companies/jr-central/kansai.md)

名古屋～亀山の全18駅を登録した。2026年12月14日の普通紙券を7区間・12分割案で比較し、武豊・東成岩から大府と名古屋を経由する駅順を検証した。伊勢鉄道経由の別払いと亀山でのIC利用境界も確認できる。

## [東海道本線の実証結果](companies/jr-central/tokaido.md)

熱海～米原と美濃赤坂支線の実86駅を登録した。大府で武豊線と接続し、駅順を追う `trace` と大人普通紙券の支払額を比較する `compare` を使える。実証日は2026年12月13日。6区間の分割比較と対象範囲は実証記録にまとめた。

## [武豊線の実証結果](companies/jr-central/taketoyo.md)

全10駅を登録し、武豊・大府の始発と終電、普通運賃、直通運転、青春18きっぷの冬季条件を確認した。2026年12月13日の武豊→名古屋は大人普通紙券で通し780円、大府で別々に購入すると680円。各駅のキロ程とIC優先表示の未照合分は通常の照会に含めない。

```sh
python3 -m analysis compare --operator jr-central --on 2026-12-13 --from jr:JRS-000010 --to jr:JRS-000076 --split jr:JRS-000001 --split jr:JRS-000073 --split jr:JRS-000074
```

## 使い始める

Python 3.10 以上でリポジトリのルートから実行する。依存パッケージの導入後はオフラインで動作する。

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m analysis validate
python3 -m unittest discover -s tests -v
```

| 目的 | コマンド |
| --- | --- |
| 練習用IDの登録例を保存せず検査 | `python3 -m analysis register tests/examples/route.json` |
| 自分で用意した1件を保存 | `python3 -m analysis register ../candidate.json --write` |
| JR東海と共通制度を日付で照会 | `python3 -m analysis query --operator jr-central --on 2026-12-13` |

照会結果はJSON。`no_data` は対象日に当てはまる確認済みの登録が0件という意味。運休や運賃0円とは判断できない。登録額の比較に対応。経路探索と距離からの運賃自動計算は未実装。

## 作業の入口

| 作業 | 参照先 |
| --- | --- |
| 任務を受ける・引き継ぐ | [AI運用規則](AGENTS.md) ・ [引継書](HANDOVER.md) ・ [変更履歴](CHANGELOG.md) |
| 部門を増やす・外部と接続する | [組織と機能](ARCHITECTURE.md) ・ [共通仕様](SPECIFICATION.md) |
| 出典を調べる・更新する | [情報管理規則](DATA_POLICY.md) ・ [出典台帳](sources/registry.json) |
| 登録する | [共通制度](common/) ・ [JR東海](companies/jr-central/) ・ [データ規格](schema/) |
| 検査・照会を実行する | [実装](analysis/) ・ [テスト](tests/) |
