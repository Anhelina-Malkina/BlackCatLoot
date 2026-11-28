# Ревью: test_discount.py, строки 1–93

Модель: gemini-flash-lite-latest

```
   1 | from datetime import date
   2 | from decimal import Decimal
   3 | 
   4 | import pytest
   5 | 
   6 | from shop import Checkout, CouponError
   7 | 
   8 | # ---------- Тестовые данные: всё в одном месте ----------
   9 | VALID_COUPON = "LOOT10"
  10 | INVALID_COUPONS = ["FAKE_COUPON", "", "   ", "LOOT1", "LOOT10!@#", "A" * 1000]
  11 | PRODUCTS_PRICE = Decimal("100.00")
  12 | DELIVERY_PRICE = Decimal("14.99")
  13 | TODAY = date(2026, 11, 27)               # купон ещё действует
  14 | AFTER_COUPON_EXPIRED = date(2026, 12, 1)  # купон уже закончился
  15 | 
  16 | # ---------- Ожидаемые результаты ----------
  17 | NO_DISCOUNT = Decimal("0.00")
  18 | EXPECTED_DISCOUNT = Decimal("10.00")              # 10 % от 100,00
  19 | EXPECTED_PRICE_AFTER_DISCOUNT = Decimal("90.00")
  20 | EXPECTED_TOTAL = Decimal("104.99")                # 90,00 + 14,99 доставка
  21 | 
  22 | 
  23 | @pytest.fixture
  24 | def checkout():
  25 |     """Новая корзина на 100,00 перед КАЖДЫМ тестом, купон действует."""
  26 |     return Checkout(products_total=PRODUCTS_PRICE, today=TODAY)
  27 | 
  28 | 
  29 | @pytest.fixture
  30 | def checkout_with_coupon(checkout):
  31 |     """Новая корзина на 100,00 с уже применённым купоном."""
  32 |     checkout.apply_coupon(VALID_COUPON)
  33 |     return checkout
  34 | 
  35 | 
  36 | @pytest.fixture
  37 | def expired_checkout():
  38 |     """Новая корзина на 100,00 в день, когда купон уже закончился."""
  39 |     return Checkout(products_total=PRODUCTS_PRICE, today=AFTER_COUPON_EXPIRED)
  40 | 
  41 | 
  42 | def test_valid_coupon_gives_10_percent_discount(checkout):
  43 |     """1. Верный купон: скидка −10,00, товары = 90,00."""
  44 |     checkout.apply_coupon(VALID_COUPON)
  45 | 
  46 |     assert checkout.discount == EXPECTED_DISCOUNT
  47 |     assert checkout.products_after_discount == EXPECTED_PRICE_AFTER_DISCOUNT
  48 | 
  49 | 
  50 | def test_total_includes_discount_and_delivery(checkout_with_coupon):
  51 |     """2. Итог: 90,00 + 14,99 доставка = 104,99 (скидка не на доставку)."""
  52 |     checkout_with_coupon.go_to_delivery_and_payment()
  53 | 
  54 |     assert checkout_with_coupon.discount == EXPECTED_DISCOUNT
  55 |     assert checkout_with_coupon.delivery == DELIVERY_PRICE
  56 |     assert checkout_with_coupon.total == EXPECTED_TOTAL
  57 | 
  58 | 
  59 | @pytest.mark.parametrize("coupon", INVALID_COUPONS)
  60 | def test_invalid_coupon_is_rejected_and_price_unchanged(checkout, coupon):
  61 |     """3. Неверный купон: ошибка, сумма осталась 100,00."""
  62 |     with pytest.raises(CouponError, match="недействителен"):
  63 |         checkout.apply_coupon(coupon)
  64 | 
  65 |     assert checkout.discount == NO_DISCOUNT
  66 |     assert checkout.total == PRODUCTS_PRICE
  67 | 
  68 | 
  69 | def test_expired_coupon_is_rejected_and_price_unchanged(expired_checkout):
  70 |     """4. Просроченный купон: ошибка, сумма осталась 100,00."""
  71 |     with pytest.raises(CouponError, match="не активен"):
  72 |         expired_checkout.apply_coupon(VALID_COUPON)
  73 | 
  74 |     assert expired_checkout.discount == NO_DISCOUNT
  75 |     assert expired_checkout.total == PRODUCTS_PRICE
  76 | 
  77 | 
  78 | def test_discount_is_kept_on_delivery_step(checkout_with_coupon):
  79 |     """5. Скидка не пропадает после перехода «Доставка и оплата»."""
  80 |     checkout_with_coupon.go_to_delivery_and_payment()
  81 | 
  82 |     assert checkout_with_coupon.step == "delivery_and_payment"
  83 |     assert checkout_with_coupon.discount == EXPECTED_DISCOUNT
  84 |     assert checkout_with_coupon.products_after_discount == EXPECTED_PRICE_AFTER_DISCOUNT
  85 | 
  86 | 
  87 | def test_same_coupon_twice_does_not_double_discount(checkout_with_coupon):
  88 |     """6. Тот же купон второй раз: ошибка, скидка осталась −10,00."""
  89 |     with pytest.raises(CouponError, match="уже применён"):
  90 |         checkout_with_coupon.apply_coupon(VALID_COUPON)
  91 | 
  92 |     assert checkout_with_coupon.discount == EXPECTED_DISCOUNT
  93 |     assert checkout_with_coupon.products_after_discount == EXPECTED_PRICE_AFTER_DISCOUNT
```

### 🎂 Итог: 🍰 Вишенка на торте
```
   /\_/\      o
  ( ♥.♥ )  .-'|'-.
  /  >  \ |~~~~~~~|
          |_______|
```
Отличная работа! Код тестов написан чисто, профессионально и полностью покрывает логику модуля скидок.

### 😋 Что уже вкусно
Отлично организованы тестовые данные и фикстуры, а использование `Decimal` для работы с ценами защищает от ошибок округления.

### 📋 Оценка по правилам
| Правило | Оценка | Комментарий |
|---|---|---|
| 1. Надежность и стабильность тестов | 🍰 | Тесты изолированы друг от друга и используют фикстуры для подготовки состояния. |
| 2. Ассерты и проверяемость результата | 🍰 | Используются точные проверки с `Decimal` и контекстные менеджеры для исключений. |
| 3. Читаемость и намерение кода | 🍰 | Код легко читать, докстринги понятно описывают суть каждого теста. |
| 4. Хардкод и тестовые данные | 🍰 | Все константы и тестовые наборы вынесены в начало файла. |
| 5. Повторяемость и DRY | 🍰 | Повторяющиеся шаги вынесены в фикстуры, а неверные купоны проверяются через параметризацию. |
| 6. Архитектура тестов | 🍰 | Структура тестов логичная, соблюдены принципы компоновки модулей. |

### 🍒 Последний штрих
Вопросов нет.
