# モックを使う場合

モックは、**システムの境界でだけ** 使う。

- 外部の API（支払い、メールなど）
- データベース（場合による。テスト用のデータベースを優先する）
- 時刻と乱数
- ファイルシステム（場合による）

モックしないもの:

- 自分のクラスやモジュール
- 中の協力者
- 自分で制御できるもの全部

## モックしやすい設計

システムの境界では、モックしやすい入口を設計する。

**1. 依存を差し込む**

外部の依存は、中で作らずに渡す。

```typescript
// モックしやすい
function processPayment(order, paymentClient) {
  return paymentClient.charge(order.total);
}

// モックしにくい
function processPayment(order) {
  const client = new StripeClient(process.env.STRIPE_KEY);
  return client.charge(order.total);
}
```

**2. 汎用の取得関数より、SDK の形の入口を優先する**

外部の操作ごとに具体的な関数を作り、条件分岐を持つ汎用の関数1つにしない。

```typescript
// 良い: 各関数が独立にモックできる
const api = {
  getUser: (id) => fetch(`/users/${id}`),
  getOrders: (userId) => fetch(`/users/${userId}/orders`),
  createOrder: (data) => fetch('/orders', { method: 'POST', body: data }),
};

// 悪い: モックの中に条件分岐が要る
const api = {
  fetch: (endpoint, options) => fetch(endpoint, options),
};
```

SDK の形にすると:

- 各モックが、1つの決まった形を返す
- テストの準備に条件分岐が要らない
- どのエンドポイントをテストが使っているか見やすい
- エンドポイントごとに型が安全になる
