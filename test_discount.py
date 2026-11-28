from datetime import date
from decimal import Decimal

import pytest

from shop import Checkout, CouponError

# ---------- Тестовые данные: всё в одном месте ----------
VALID_COUPON = "LOOT10"
INVALID_COUPONS = ["FAKE_COUPON", "", "   ", "LOOT1", "LOOT10!@#", "A" * 1000]
PRODUCTS_PRICE = Decimal("100.00")
DELIVERY_PRICE = Decimal("14.99")
TODAY = date(2026, 11, 27)               # купон ещё действует
AFTER_COUPON_EXPIRED = date(2026, 12, 1)  # купон уже закончился

# ---------- Ожидаемые результаты ----------
NO_DISCOUNT = Decimal("0.00")
EXPECTED_DISCOUNT = Decimal("10.00")              # 10 % от 100,00
EXPECTED_PRICE_AFTER_DISCOUNT = Decimal("90.00")
EXPECTED_TOTAL = Decimal("104.99")                # 90,00 + 14,99 доставка


@pytest.fixture
def checkout():
    """Новая корзина на 100,00 перед КАЖДЫМ тестом, купон действует."""
    return Checkout(products_total=PRODUCTS_PRICE, today=TODAY)


@pytest.fixture
def checkout_with_coupon(checkout):
    """Новая корзина на 100,00 с уже применённым купоном."""
    checkout.apply_coupon(VALID_COUPON)
    return checkout


@pytest.fixture
def expired_checkout():
    """Новая корзина на 100,00 в день, когда купон уже закончился."""
    return Checkout(products_total=PRODUCTS_PRICE, today=AFTER_COUPON_EXPIRED)


def test_valid_coupon_gives_10_percent_discount(checkout):
    """1. Верный купон: скидка −10,00, товары = 90,00."""
    checkout.apply_coupon(VALID_COUPON)

    assert checkout.discount == EXPECTED_DISCOUNT
    assert checkout.products_after_discount == EXPECTED_PRICE_AFTER_DISCOUNT


def test_total_includes_discount_and_delivery(checkout_with_coupon):
    """2. Итог: 90,00 + 14,99 доставка = 104,99 (скидка не на доставку)."""
    checkout_with_coupon.go_to_delivery_and_payment()

    assert checkout_with_coupon.discount == EXPECTED_DISCOUNT
    assert checkout_with_coupon.delivery == DELIVERY_PRICE
    assert checkout_with_coupon.total == EXPECTED_TOTAL


@pytest.mark.parametrize("coupon", INVALID_COUPONS)
def test_invalid_coupon_is_rejected_and_price_unchanged(checkout, coupon):
    """3. Неверный купон: ошибка, сумма осталась 100,00."""
    with pytest.raises(CouponError, match="недействителен"):
        checkout.apply_coupon(coupon)

    assert checkout.discount == NO_DISCOUNT
    assert checkout.total == PRODUCTS_PRICE


def test_expired_coupon_is_rejected_and_price_unchanged(expired_checkout):
    """4. Просроченный купон: ошибка, сумма осталась 100,00."""
    with pytest.raises(CouponError, match="не активен"):
        expired_checkout.apply_coupon(VALID_COUPON)

    assert expired_checkout.discount == NO_DISCOUNT
    assert expired_checkout.total == PRODUCTS_PRICE


def test_discount_is_kept_on_delivery_step(checkout_with_coupon):
    """5. Скидка не пропадает после перехода «Доставка и оплата»."""
    checkout_with_coupon.go_to_delivery_and_payment()

    assert checkout_with_coupon.step == "delivery_and_payment"
    assert checkout_with_coupon.discount == EXPECTED_DISCOUNT
    assert checkout_with_coupon.products_after_discount == EXPECTED_PRICE_AFTER_DISCOUNT


def test_same_coupon_twice_does_not_double_discount(checkout_with_coupon):
    """6. Тот же купон второй раз: ошибка, скидка осталась −10,00."""
    with pytest.raises(CouponError, match="уже применён"):
        checkout_with_coupon.apply_coupon(VALID_COUPON)

    assert checkout_with_coupon.discount == EXPECTED_DISCOUNT
    assert checkout_with_coupon.products_after_discount == EXPECTED_PRICE_AFTER_DISCOUNT