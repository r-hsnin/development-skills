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

**同じことを繰り返すだけのテスト**: 期待する値が実装をなぞっているため、作り方の時点で通ることが決まっている。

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
