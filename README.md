# JR交通情報基盤

上位の生成AIや人から、対象事業者・利用日・調査条件を受け取り、交通情報とその根拠を返す。情報を集め、適用期間と出典を検証し、改定前の情報も追跡できるように保つ。

最初の担当は [JR東海](companies/jr-central/README.md)。JR各社を同じリポジトリに追加し、私鉄・バス・船舶・航空との接続には名前空間付きIDを使う。初期版の収録状況は [引継書](HANDOVER.md) に記す。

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
| 武豊線の登録例を保存せず検査 | `python3 -m analysis register tests/examples/route.json` |
| 自分で用意した1件を保存 | `python3 -m analysis register candidate.json --write` |
| JR東海と共通制度を日付で照会 | `python3 -m analysis query --operator jr-central --on 2026-12-13` |

照会結果はJSON。`no_data` は対象日に当てはまる確認済みの登録が0件という意味。運休や運賃0円とは判断できない。現段階の機能は台帳の検査、追加、条件抽出まで。経路探索や運賃計算は未実装。

## 作業の入口

| 作業 | 参照先 |
| --- | --- |
| 任務を受ける・引き継ぐ | [AI運用規則](AGENTS.md) ・ [引継書](HANDOVER.md) ・ [変更履歴](CHANGELOG.md) |
| 部門を増やす・外部と接続する | [組織と機能](ARCHITECTURE.md) ・ [共通仕様](SPECIFICATION.md) |
| 出典を調べる・更新する | [情報管理規則](DATA_POLICY.md) ・ [出典台帳](sources/registry.json) |
| 登録する | [共通制度](common/) ・ [JR東海](companies/jr-central/) ・ [データ規格](schema/) |
| 検査・照会を実行する | [実装](analysis/) ・ [テスト](tests/) |
