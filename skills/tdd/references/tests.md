# 良いテストと悪いテスト

## 良いテスト

**統合の形**: 中の部品のモックではなく、本物の入口を通してテストする。

```typescript
// 良い: 観察できる動きをテストする
test("user can checkout with valid cart", async () => {
  const cart = createCart();
  cart.add(product);
  const result = await checkout(cart, paymentMethod);
  expect(result.status).toBe("confirmed");
});
```

特徴:

- 利用者や呼び出し側が気にする動きをテストする
- 公開された入口だけを使う
- 中身の組み替えに耐える
- 何をするか（WHAT）を書き、どうするか（HOW）は書かない
- テスト1件につき、論理的な確認は1つ

## 悪いテスト

**実装の詳しい内容に結びついたテスト**: 中の構造に結びついている。

```typescript
// 悪い: 実装の詳しい内容をテストする
test("checkout calls paymentService.process", async () => {
  const mockPayment = jest.mock(paymentService);
  await checkout(cart, payment);
  expect(mockPayment.process).toHaveBeenCalledWith(cart.total);
});
```

危ない印:

- 中の協力者をモックしている
- 非公開のメソッドをテストしている
- 呼び出しの回数や順序を確認している
- 動きが変わっていない組み替えでテストが壊れる
- テストの名前が「何をするか」ではなく「どうするか」を書いている
- 入口ではなく、外の手段で確かめている

```typescript
// 悪い: 入口を迂回して確かめる
test("createUser saves to database", async () => {
  await createUser({ name: "Alice" });
  const row = await db.query("SELECT * FROM users WHERE name = ?", ["Alice"]);
  expect(row).toBeDefined();
});

// 良い: 入口を通して確かめる
test("createUser makes user retrievable", async () => {
  const user = await createUser({ name: "Alice" });
  const retrieved = await getUser(user.id);
  expect(retrieved.name).toBe("Alice");
});
```

**同じことを繰り返すだけのテスト**: 期待する値が実装をなぞっていて、実装と同じ誤りを共有すると、その誤りを見逃す。

```typescript
// 悪い: 期待する値を、コードが計算するのと同じ方法で計算し直している
test("calculateTotal sums line items", () => {
  const items = [{ price: 10 }, { price: 5 }];
  const expected = items.reduce((sum, i) => sum + i.price, 0);
  expect(calculateTotal(items)).toBe(expected);
});

// 良い: 期待する値は、独立した既知のリテラル
test("calculateTotal sums line items", () => {
  expect(calculateTotal([{ price: 10 }, { price: 5 }])).toBe(15);
});
```

## 性質で確かめるテスト

**良い性質**: 入力を自動で作らせ、仕様から取った性質を確かめる。

```typescript
// 良い: 変換の往復は元に戻る、という仕様そのものの性質
// 生成する文字列は、この例で合意した範囲（英字、数字、空白、% の最大20文字）に限る
const textInScope = fc
  .array(
    fc.constantFrom(
      ..."abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 %"
    ),
    { maxLength: 20 }
  )
  .map((chars) => chars.join(""));

test("encode then decode returns the original value", () => {
  fc.assert(
    fc.property(textInScope, (text) => {
      expect(decode(encode(text))).toBe(text);
    })
  );
});
```

この例は、変換と逆変換の両方を合意した公開の入口から呼べることが前提である。生成する文字列の範囲は、入口の合意で決めた範囲に合わせる。範囲が変われば、生成の定義もそれに合わせて直す。

往復の性質だけでは、変換する側と戻す側が両方とも入力をそのまま返す手抜きでも通ってしまう。変換の形そのものに仕様がある場合は、決まった入力と変換結果の組を、例のテストで固定する。

```typescript
// 往復とは別に、変換結果そのものを固定する
test("encode produces the specified form for a known input", () => {
  expect(encode("a b")).toBe("a%20b");
});
```

**良い性質（並び替え）**: 結果の性質で確かめる。呼び出す前の入力を控えておく。

```typescript
// 良い: 小さい順であることと、各値の個数が元と同じであること
test("sort orders values and keeps every value", () => {
  fc.assert(
    fc.property(fc.array(fc.integer()), (values) => {
      const original = [...values];
      const result = sort(values);
      expect(result.length).toBe(original.length);
      for (let i = 1; i < result.length; i++) {
        expect(result[i - 1]).toBeLessThanOrEqual(result[i]);
      }
      expect(countByValue(result)).toEqual(countByValue(original));
    })
  );
});
```

**悪い性質**: 実装と期待する側が、同じ誤りを共有している。前提として、対象の `sort` は大きい順を返す実装になっている（仕様は小さい順）。

```typescript
// 悪い: 仕様は小さい順なのに、期待値も大きい順で作っている
// [1, 2] では結果も期待値も [2, 1] になり、このテストは通るが仕様には反している
test("sort orders values", () => {
  fc.assert(
    fc.property(fc.array(fc.integer()), (values) => {
      const expected = [...values].sort((a, b) => b - a);
      expect(sort(values)).toEqual(expected);
    })
  );
});
```

期待値は、対象を呼ぶ前に作る。呼んだ後に作ると、対象が元の配列を書き換える作りの場合に、書き換わった後の配列から期待値が作られてしまう。

確かめる内容は、結果の性質（小さい順に並んでいる、要素の数が同じ、元の要素が同じ個数だけ残っている）の形で書く。なお、期待値を別の正しい実装（標準の並び替えなど）で作る形は、この悪い例とは違う。作っている対象とは独立した答え合わせであり、対象の誤りを拾える。

注記: 上のコードは TypeScript と fast-check の形で書いた例である。ほかの言語では、プロジェクトで使っている道具の書き方に置き換える。`countByValue` は、値ごとの個数を数える補助として置く想定で、実際のコードではプロジェクト側の書き方に合わせる。
