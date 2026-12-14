# development-skills

コーディングエージェントのための、開発作業のスキル集です。

依頼の整理から設計、実装、レビュー、変更の取り込み、振り返りまで、25件の手順を収めています。

## 導入と使い方

Agent Skills 形式です。`skills/` の下から使いたいフォルダーを選び、利用環境のスキル置き場にフォルダーごとコピーしてください。`SKILL.md` が手順、`agents/openai.yaml` が表示と呼び出しの設定です。`references/` と `scripts/` がある場合は一緒にコピーします。

進め方が決まっていれば、該当するスキルを直接使います。依頼文を整えたいときや複数の手順で迷うときは、`intake` に「この依頼を具体化して。文案だけ返して」「使う手順と順序だけ教えて」のように頼めます。案内だけなら作業は始めません。全体の9原則と優先順を見るには `principles` を明示して指定します。`wizard` も明示して依頼したときだけ使います。

### 単体で使う場合

単体で使う場合に、条件によって参照が必要なスキルは次のとおりです。必要な手順が読めない場合は、その部分を保留し、確認できた範囲を伝えます。

- `code-review` で未コミットの差分全体を確認する場合は、`bind-review-to-revision` で未追跡ファイルを含む対象版を特定します。
- `grilling` で合意した用語を用語集に書く場合は、`domain-modeling` を使います。読めない場合も質問と用語の文案作成はできます。
- `tdd` でテストから呼ぶ機能の設計自体を検討する場合は、`codebase-design` の用語を参照します。
- `diagnosing-bugs` で調査の前提が崩れ、進め方や修正範囲の合意を取り直す場合は、`grilling` を使います。

`diagnosing-bugs` から修正を `tdd` に渡す場合と、`figure-it-out` から比較を `arena` に依頼する場合は、それぞれの本文に、参照先を使えないときの進め方があります。

ほかの仕事への案内は、その仕事を行うときに参照します。`principles` の対応表のリンクや `intake` の候補をすべて確認するには、一式を同じ配置で用意してください。

### 作業に応じて必要なもの

- `figure-it-out` の移行検査には Python 3.10 以降、`bind-review-to-revision` の照合スクリプトには Python 3.6 以降が必要です。
- `arena` では複数の作り手が独立に候補を用意します。`codebase-design` の複数案を並行して設計する手順は、3人以上の担当に分けられる場合に使います。`shipping` で変更を取り込むには、作者以外の担当による確認が必要です。
- `explain-before-shorten` は説明文を扱います。形式ごとの実装や表示の確認には、導入先で利用できる手順を併用してください。

## スキルの一覧

### 依頼の整理と方針

- [intake](skills/intake/SKILL.md)　着手前に「何をどこまでやるか」を言い直すとき、「人に頼める文にして」と元の範囲で依頼文を具体化するとき、進め方が競合して「どれを先に？」と順序を決めるときに使う。案内だけなら実行しない。
- [principles](skills/principles/SKILL.md) **明示指定のみ**　開発作業の全体方針9つと、各原則がどのスキルの手順に埋め込まれているかを示す対応表。設計、レビュー、振り返りで判断の軸が必要なときに、明示的に呼ばれて使う。自動では選ばれない。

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
