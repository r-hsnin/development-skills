# development-skills

コーディングエージェントのための、開発作業のスキル集です。

依頼の整理から設計、実装、レビュー、変更の取り込み、振り返りまで、25件の手順を収めています。

## 導入と使い方

Agent Skills 形式です。`skills/` の下から使いたいフォルダーを選び、利用環境のスキル置き場にフォルダーごとコピーしてください。`SKILL.md` が手順、`agents/openai.yaml` が表示と呼び出しの設定です。`references/` と `scripts/` がある場合は一緒にコピーします。

使うスキルが決まっていれば、直接指定できます。進め方に迷ったときは、`intake` に「この依頼に合う手順と順序だけ教えて」と頼めます。案内だけなら作業は始まりません。「人に頼めるように依頼文を具体化して。文案だけ返して」と頼むこともできます。

方針が競合したときの考え方は「`principles` を使って何を優先するか教えて」と指定して確認できます。`principles` と `wizard` は明示して依頼したときだけ使えます。[9原則と手順の対応表](skills/intake/references/principles.md)は `intake` に付属します。

### 一部のスキルだけを導入する場合

必要なスキルの組み合わせは、作業の内容によって変わります。

| 使うスキル | 作業 | 参照するスキル |
|---|---|---|
| `code-review` | 未コミットの差分全体のレビューで、未追跡ファイルを含む対象版を特定する | `bind-review-to-revision` |
| `grilling` | 合意した用語を用語集に記録する | `domain-modeling` |
| `tdd` | テストから呼ぶ機能の設計自体を検討する | `codebase-design` |
| `diagnosing-bugs` | 調査の前提が崩れ、進め方や修正範囲について合意を取り直す | `grilling` |

`grilling` 単体でも質問と用語の文案作成ができます。`diagnosing-bugs` で `tdd` を使えない場合と、`figure-it-out` で `arena` を使えない場合の進め方は、それぞれの本文にあります。

### 作業に応じて必要なもの

- `figure-it-out` の移行検査には Python 3.10 以降、`bind-review-to-revision` の照合スクリプトには Python 3.6 以降が必要です。
- 複数の案を並行して作る手順は、別のエージェントに作業を分担できる環境を想定しています。`arena` では複数のエージェントが独立に候補を作り、別のエージェントが採点します。`codebase-design` で設計案を並行して作る場合は、3つ以上のエージェントに分担します。
- `shipping` で変更を取り込むには、変更の作成者とは別のエージェントや人による動作確認が必要です。
- `explain-before-shorten` が扱うのは説明文です。形式ごとの実装や表示の確認には、導入先の手順が必要です。

## スキルの一覧

### 依頼の整理と方針

- [intake](skills/intake/SKILL.md)　依頼を受けて進め方を選ぶときに、完了条件、作業範囲、確かめ方、操作の権限を確認し、合うスキルと使う順序を案内する。個別のスキルの指定を優先する。必要に応じて依頼を言い直し、依頼文を具体化する。
- [principles](skills/principles/SKILL.md) **明示指定のみ**　開発作業の9原則を確認し、方針が競合するときや操作の権限に迷うときに、何を優先するかを場面ごとに判断する。明示して依頼されたときだけ使う。

### 調査

- [repo-research](skills/repo-research/SKILL.md)　リポジトリ内の問いを一次資料で調べ、主張ごとに出典を示す調査記録を作るときに使う。保存できない場合は回答にまとめる。現在の動作や採用理由だけを答える場合は how を使う。
- [how](skills/how/SKILL.md)　現在の仕組みや置き場をコードから、採用理由や経緯をPR・コミットから調べて答えるときに使う。調査記録の保存はrepo-researchを使う。
- [grounded-claims](skills/grounded-claims/SKILL.md)　調査や文書で述べる主張・数値を一次資料や測定条件と照合するときに使う。調査自体は目的に合う手順で進める。

### 合意と仕様

- [grilling](skills/grilling/SKILL.md)　資料や試行で決まらず、本人の選択で成果が変わるときに使う。推奨付きで質問し、必要なら用語と判断理由を記録する。進め方の案内だけなら使わない。
- [to-questionnaire](skills/to-questionnaire/SKILL.md)　判断する人が別にいて、背景と選択肢を含む質問票を渡すときに使う。
- [to-spec](skills/to-spec/SKILL.md)　合意の記録だけでは別の担当が実装や試験に進めず、仕様書が要るときに使う。

### 計画

- [to-tickets](skills/to-tickets/SKILL.md)　仕様や計画を確認できる作業に分け、依存関係や複数のPRの順序を決めるときに使う。
- [figure-it-out](skills/figure-it-out/SKILL.md)　既存の手順が合わず、完了条件、確認方法、移行の切り替え順から設計するときに使う。

### 設計と比較

- [codebase-design](skills/codebase-design/SKILL.md)　モジュールの責務や呼び出し方を設計し、利用例で案を比べるときに使う。
- [domain-modeling](skills/domain-modeling/SKILL.md)　用語の意味が割れ、具体例とコードで確かめて用語集に残すときに使う。判断理由の記録はgrillingで扱う。
- [statechart](skills/statechart/SKILL.md)　状態や遷移の違いが判断を左右し、図や表で守る条件と違反する経路を調べるときに使う。
- [prototype](skills/prototype/SKILL.md)　まだ見比べられない設計や動きを、捨てる前提の試作で確かめるときに使う。
- [arena](skills/arena/SKILL.md)　比較で採否が変わる論点があり、独立に作った複数案を同じ基準で評価して一案にまとめるときに使う。

### 実装と設定

- [tdd](skills/tdd/SKILL.md)　機能追加や不具合修正でコードを書くときに使う。先にテストの失敗を確かめ、最小の実装で通す。
- [wizard](skills/wizard/SKILL.md) **明示指定のみ**　人にしかできない設定や認証情報の登録について、段階ごとの案内を明示的に頼まれたときに使う。

### 不具合の調査とレビュー

- [diagnosing-bugs](skills/diagnosing-bugs/SKILL.md)　不具合や性能低下を調べるときに使う。症状を再現し、難しければログや計測から原因を絞る。
- [code-review](skills/code-review/SKILL.md)　コードの差分全体を決まりと仕様でレビューする、または採否を左右する懸念だけを再現するときに使う。設計案も扱い、懸念だけなら再現から始めて結果を報告する。
- [bind-review-to-revision](skills/bind-review-to-revision/SKILL.md)　レビューや検証の結果を記録するときに使う。確認した版と受け入れる版が一致するか確かめる。

### 変更の監視と取り込み

- [babysit](skills/babysit/SKILL.md)　進行中のPRの監視やレビュー・CIへの対応を頼まれたときに使う。監視だけなら報告まで。競合の解消やマージはしない。
- [shipping](skills/shipping/SKILL.md)　確認済みのPRを公開に向けて順に取り込む準備や実施を任されたときに使う。マージ直前に承認を得る。

### 説明と改善

- [explain-before-shorten](skills/explain-before-shorten/SKILL.md)　資料、メール、画面の説明文を新しく書く、または意味を保って短くするときに使う。会話内の要約や仕様・構成を決める作業は除く。
- [retro](skills/retro/SKILL.md)　終えた仕事を振り返り、使ったスキル、決まり、道具、資料の改善候補を根拠とともに報告するときに使う。繰り返す誤りの再発防止を実施する場合は correct で扱う。
- [correct](skills/correct/SKILL.md)　同じ誤りが繰り返され、設計や型、検査、テストで再発を防げるか実例で確かめるときに使う。

## 参考にしたもの

このスキル集は、Matt Pocock の [skills](https://github.com/mattpocock/skills) と、Lauren Tan の pstack（Cursor 公式プラグインリポジトリ内）を参考に、再編して作りました。

## 利用条件

[MIT License](LICENSE) に従って利用できます。
