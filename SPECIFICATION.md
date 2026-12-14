# 共通仕様 v1

データはUTF-8のJSON。各台帳は配列で、空なら `[]` を置く。コマンドに渡す登録候補は1件のオブジェクト。日付は日本時間の `YYYY-MM-DD`。機械検査用の定義は [事実](schema/record.schema.json) と [出典](schema/source.schema.json) を参照する。

## 識別子と管理単位

| 項目 | 意味 |
| --- | --- |
| `operator_id` | 担当部門。`jr-central` 等のディレクトリ名、または制度専用の `common` |
| `subject_id` | 対象の永続ID。`名前空間:対象ID` の形式で、JRは `jr:JRS-000010` のように表す |
| `record_id` | 事実の各適用期間に付ける全体一意のID。例は `JRC-ROUTE-000001` |
| `source_id` | [出典台帳](sources/registry.json) の資料・版に付ける全体一意のID。例は `S010` |

試作版の駅ID `JRS-…` と路線ID `JRC-…` は `jr:` を付けて継承する。公式の駅番号とは別に管理する。共同使用駅のIDは共有し、駅の管理会社と列車の運行会社は属性で分ける。外部の接続先には相手側の名前空間とIDを使う。

## 事実を1件に分ける基準

一つの対象・属性・条件・期間につき一つの値を記録する。`kind` が種別、`attribute` が属性、`value` が値。`conditions` は適用条件を表す文字列の辞書で、条件がなければ `{}`。属性名と条件名には英小文字、数字、アンダースコアを使う。

| `kind` | 主な属性と条件 |
| --- | --- |
| `rule` | 制度IDごとの規則・例外。適用する券種や区間を条件に含める |
| `station` ・ `route` | `name` 等。距離は非負のkmで `line_origin_km`、`section_origin_km`、`converted_km` を区別する。駅別の路線距離は駅IDを対象とし `route_id` を条件に置く |
| `fare` | `amount_yen` は非負整数。`from`、`to`、`via`、`passenger`、`ticket` が必須。区間と経路に固定IDを使い、紙・IC・企画券、運賃・各料金を分ける |
| `timetable` | 駅IDごとの `arrival` または `departure`。時刻は `00:00` から `23:59`。`service_id`、`calendar`、運行日からの日差 `day_offset`（文字列の `0` または `1`）が必須 |
| `transfer` | 乗換元を対象、`to` を相手側のIDとする。例として `walk_minutes` は徒歩所要分数 |

重複判定は種別、対象、属性、条件の組を使う。条件の並び順と時刻の日差は同一性に影響しない。同一部門内と、共通・各社間で期間の重複を禁止する。状態や出典、値を変えても同じ判定になる。異なる会社の個別情報は共存できる。IDの別名や条件の意味上の重複は登録前に人または担当AIが照合する。

## 期間と根拠

- `valid_from` と `valid_to` は両端を含む。終了未定は `valid_to: null`。開始不明は未検証に限り `valid_from: null` とし、重複検査では過去側に制限を設けない。
- `checked_at` は資料・事実を確認した日、`updated_at` は事実の最終編集日。事実の確認日は出典確認日・編集日を超えない。未来の改定は、確認日と区別して適用日に記す。
- `locator` にページ・条項・表の行などの根拠位置を記す。`status` は `provisional` または `verified`。前者だけに `pending_reason` を必ず付ける。
- 台帳の `publisher`、`title`、`url`、`edition` は発行主体、資料名、公開URL、版を表す。版が表示されない場合は `null`。`type` と `role` の使い分けは [情報管理規則](DATA_POLICY.md) を参照する。

## 外部からの利用

`python3 -m analysis query --operator jr-central --on 2026-12-13 --subject jr:JRC-001` は日付・対象IDで絞り込む。`--subject` を省けば部門全体と共通制度を返す。結果は次のようなJSONで、`records` に事実、`sources` にその出典だけを収める。

```json
{
  "schema_version": 1,
  "operator_id": "jr-central",
  "on": "2026-12-13",
  "subject_id": "jr:JRC-001",
  "status": "no_data",
  "records": [],
  "sources": []
}
```

`matched` は期間内の確認済み情報あり、`no_data` は0件。いずれも終了コード0。検査失敗や入力エラーは非ゼロで標準エラーに出す。対象日は台帳上の適用期間を絞るために使う。曜日・例外日・券種などの条件判定は呼出側で別途行う。破壊的な変更では `schema_version` を上げ、移行手順を変更履歴に残す。

## 第002号の拡張

### 期間と複数出典

`period_basis` は新規登録時に指定する。従来のレコードは未指定のまま読める。

| 指定値 | 日付の解釈 |
| --- | --- |
| `effective` | 施行日・運行開始日・発売日・利用開始日など公表された適用範囲。発売や購入を基準にする場合は `conditions.period` に `sale` または `purchase` を記す |
| `edition` | 原典の「現在」表示や報告基準日を、この版で照会できる最初の日とする。制度の創設日・設備の導入日は確定しない |
| `observation` | その日の照会結果・掲載状態。開始と終了は同じ日を必須とする。検索操作をした日と乗車対象日は異なる場合がある |
| `unknown` | 適用範囲不明。両端とも `null`、未検証限定 |

`edition` と `effective` の終期 `null` は、現在の登録版に終了日の情報がないことを示す。将来の実施を保証しない。`on` は記録の基準日と照合するため、発売・購入と利用の各条件は別に評価する。

主たる `source_id`・`locator` に加え、`references` に同じ2項目を持つオブジェクトを配列で指定できる。全出典に部門・確認日・公式性の検査を行い、照会結果でも参照先を返す。出典の版は [原典台帳](sources/registry.json)、個々の適用期間は事実側に保存する。

### 路線・駅・運賃の取扱い

- `sequence` は起点を1とする整数。`station_number` とともに `route_id` が必須。同一路線で期間の重なる同じ番号・同じ順序を別駅に割り当てられない。`previous_segment_km` は配列上の直前駅からの営業キロ。`connecting_route` の `none` は指定した接続範囲内で該当なしを示す。
- `fare` は `subject_id` と `conditions.from` を同じ駅IDとし、`to` は別駅とする。`via` は路線IDを経路順に `>` でつなぐ。`ticket` は普通紙券 `paper`、IC残額 `ic` を区別する。今回の `amount_yen` は大人片道で支払う普通運賃と対象料金の合計。個別料金をもう一度足さない。
- `query --kind timetable` の `--calendar` は `weekday` または `weekend_holiday` を選ぶ。未指定なら両表が対象。実証での `service_id` は発駅時刻表上の枠を識別する内部IDで、列車番号ではない。`role` は `first`、`last`、`first_nagoya_direct`。同じ日でも臨時変更は別に確認する。

### 比較コマンド

`compare --operator ID --on YYYY-MM-DD --from 駅ID --to 駅ID` は確認済みの大人片道額を返す。`--ticket` は既定で `paper`。複数の `--split 駅ID` はそれぞれ独立した1駅分割案を表す。

`through` が通し、`splits` が候補別の合計。`difference_yen` は分割額から通し額を引いた値。どちらかが不明なら差額を出さない。照合する条件は発着、経路、人数区分、券種だけの標準レコードに限定する。複数経路が残る場合は `ambiguous`、不足なら `no_data` とし、該当区間を `unresolved` で示す。逆向きの料金、乗換可能性、未登録区間の推計は扱わない。実行例は [引継書](HANDOVER.md) を参照する。

## 第003号の拡張

駅を重複させず本線・支線と運行系統を扱うため、v1の属性と条件を追加する。既存の登録・照会形式とIDは維持する。

- `section_id` は調査区間のID。路線を対象に `from` と `to` で両端を表し、区間IDの重複期間を検査する。別線の設備は対象路線に `conditions.section_id` と両端を指定する。`length_km` は区間別の実長、`network_length_km` は別線等を含む公表総延長。区間分割時の距離は `section_length_km` で管理する。
- 駅の `section_origin_km` は収録路線の起点から測る。優先区間の境界でリセットしない。東京起点の `line_origin_km` と区別する。番号の表示を確認できない路線は `numbering_status` に `not_shown`、本線番号だけを参照する場合は `main_only`。仮の番号や空文字を発行しない。
- 複数の `connecting_route` は `conditions.to` を相手の路線IDとし、値と一致させる。`none` の `scope=jr_passenger` は同じ駅での他のJR旅客線だけを対象とする。外部IDは当基盤の参照用で、相手側とのID対応は連携時に合意する。駅外の `transfer` は駅IDで方向を表す。`walk_minutes` は徒歩目安、`scheduled_interval_minutes` は特定の照会で同駅における着発時刻の差。どちらも接続を保証しない。
- `boundary_operator` は隣接事業者、`adjacent_ic_area` は隣接ICエリア。`ic_area` は対象区間を両端込みで示す。`sf_cross_area` はIC残額でのエリアまたぎ可否で、定期券の可否や引去額とは独立。`rule.base_yen` は規則上の額で、`compare` には `fare.amount_yen` だけを使う。
- `timetable` の `scope=local_rapid` は普通・快速系を対象とする。同駅・路線・方向・曜日区分・発着別で `first` と `last` は期間内に各1件。行先や種別が異なる場合も競合を検出する。`train_class` は発駅掲示での種別。深夜0時台の `day_offset=1` は指定した運行日の翌日。

### 路線を指定した駅順の照会

`trace --operator ID --on YYYY-MM-DD --from 駅ID --to 駅ID --via 路線ID` は `--via` を乗車順に繰り返す。区間両端を含む `stations`、接続駅IDの `junctions` と根拠を返す。接続は両方の路線に同一駅IDがあり、相互の接続記録がある場合に限る。接続駅は1回だけ出力する。`record_ids` は駅名と駅順、`connection_ids` は接続根拠のレコードID。

同一路線の再指定と同駅発着は入力エラー。日付に対応した駅名・連続した順序・接続が欠ける場合は `no_data`、乗換駅が複数なら `ambiguous`。列車の停車駅、運行可否、経路の優劣は判定しない。[実行例](companies/jr-central/tokaido.md)を参照。

## 第004号の補足

- `compare` は額が揃った各分割案に `savings_yen` を追加する。値は `max(0, -difference_yen)`。0は同額または割高を示す。欠測や複数経路で比較できない場合は両フィールドを返さない。登録済みの2枚と通し額だけを比較する。既存の応答に項目を追加するため規格v1を維持する。
- 関西本線は路線起点と収録起点が名古屋で一致し、駅別累計を `line_origin_km` に一本化する。`track_layout` の全線区分と分岐点を含む区間別候補は別に管理する。未確認の区間を単線とみなさない。
- `counter_hours` は駅での販売時間と閉鎖時間。`transfer` の `next_route` は同一駅での乗換先路線。`pass_valid` は指定企画券の対象区間での有効性、`ic_accepted` は指定媒体の利用可否。`announced_expansion` は公表時の計画のみを表し、`ic_area` の範囲を変更しない。`seat_restriction` は対象期間・列車の座席条件に限る。

## 第005号の補足

`trace` の任意引数 `--junction` は路線間ごとに1駅ずつ乗車順に指定する。未指定時の動作は維持する。候補にない接続は `no_data`、指定数の不一致は入力エラー。成功時に `repeated_stations`（再通過する駅ID）と `fare_review_required` を追加する。物理的な重複線路、運賃計算上の同一線路、重複乗車特例の自動判定は行わない。
