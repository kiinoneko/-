# JR東海情報部門

担当IDは `jr-central`。JR東海が扱う路線、駅、制度、きっぷ、運賃、時刻、他社接続を調べる。共通制度の扱いは [共通仕様](../../SPECIFICATION.md) に従う。

## 登録済み路線

[武豊線（大府～武豊）の実証記録](taketoyo.md) に駅別一覧、運賃の内訳、ダイヤ、企画券と根拠をまとめた。次の路線は [標準業務手順](../../OPERATIONS.md) に従う。

## 新規登録

1. [出典台帳](../../sources/registry.json) で対象資料を探す。路線図は S004、きっぷの案内は S005・S006、時刻表の入口は S007、約款と規則の目次は S008・S009。規則本文の総則は S010、普通旅客運賃は S011。
2. [練習用の候補例](../../tests/examples/route.json) を参考に、リポジトリ外の作業ファイルに1件を書く。例の仮IDは本番に保存せず、実データには期間根拠を付ける。IDの既存使用と根拠位置を確認する。
3. ルートで以下を実行する。最初のコマンドは保存先を確認するだけ。`--write` を付けると新規1件を追加する。

```sh
python3 -m analysis register ../candidate.json
python3 -m analysis register ../candidate.json --write
python3 -m analysis validate
python3 -m unittest discover -s tests -v
git diff
```

[未検証](provisional.json) は照会結果から除外される。[確認済み](verified.json) に移す際は [情報管理規則](../../DATA_POLICY.md) に従い両台帳を編集する。`register` は新規追加専用。保存後に検査してから、変更履歴・引継書と一緒にコミットする。

## 調査上の注意

駅間距離を調べるときは路線起点と収録区間の起点を区別する。運賃を調べるときは営業キロ、換算キロ、運賃計算キロ、特定運賃、加算額、適用券種を確認する。時刻表の検索入口を閲覧できたことだけで、特定日の運行を確定しない。
