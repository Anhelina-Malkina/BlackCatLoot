from datetime import date
from decimal import Decimal


class CouponError(Exception):
    """Ошибка купона: неверный, просроченный или уже применён."""


# Купоны магазина: код -> скидка в процентах и последний день действия
COUPONS = {
    "LOOT10": {"percent": 10, "valid_until": date(2026, 11, 30)},
}

DELIVERY_PRICE = Decimal("14.99")  # курьерская доставка


class Checkout:
    """Оформление заказа в магазине BlackCatLoot."""

    def __init__(self, products_total, today):
        self.products_total = Decimal(products_total)
        self.today = today
        self.coupon = None
        self.discount = Decimal("0.00")
        self.delivery = None          # доставка считается на следующем шаге
        self.step = "summary"         # шаг «Итого»

    def apply_coupon(self, code):
        if code not in COUPONS:
            raise CouponError("Купон недействителен или сейчас не активен")
        if self.coupon == code:
            raise CouponError("Этот купон уже применён")
        coupon = COUPONS[code]
        if self.today > coupon["valid_until"]:
            raise CouponError("Купон недействителен или сейчас не активен")
        self.coupon = code
        self.discount = (self.products_total * coupon["percent"] / 100).quantize(Decimal("0.01"))

    def go_to_delivery_and_payment(self):
        self.step = "delivery_and_payment"   # кнопка «Доставка и оплата»
        self.delivery = DELIVERY_PRICE

    @property
    def products_after_discount(self):
        return self.products_total - self.discount

    @property
    def total(self):
        delivery = self.delivery or Decimal("0.00")
        return self.products_after_discount + delivery