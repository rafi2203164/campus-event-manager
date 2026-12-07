"""Strategy pattern: interchangeable discount rules."""
from datetime import datetime

VALID_COUPONS = {"RUET15": 15}
EARLY_BIRD_DAYS = 14


class DiscountStrategy:
    label = "No discount"

    def apply(self, price):
        raise NotImplementedError


class NoDiscount(DiscountStrategy):
    label = "No discount"

    def apply(self, price):
        return price


class PercentageDiscount(DiscountStrategy):
    def __init__(self, percent, label):
        self.percent = percent
        self.label = label

    def apply(self, price):
        return round(price * (100 - self.percent) / 100, 2)


class EarlyBirdDiscount(PercentageDiscount):
    def __init__(self):
        super().__init__(10, "Early bird 10%")


class CouponDiscount(PercentageDiscount):
    def __init__(self, code, percent):
        super().__init__(percent, "Coupon " + code + " " + str(percent) + "%")


def select_discount(event_date, coupon_code, today):
    """Choose the discount rule that applies to this booking."""
    code = (coupon_code or "").strip().upper()
    if code:
        if code not in VALID_COUPONS:
            raise ValueError("Invalid coupon code")
        return CouponDiscount(code, VALID_COUPONS[code])

    event_day = datetime.strptime(event_date, "%Y-%m-%d").date()
    if (event_day - today).days >= EARLY_BIRD_DAYS:
        return EarlyBirdDiscount()
    return NoDiscount()
