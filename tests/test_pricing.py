import os
import pytest

from orderlab.pricing import final_total, subtotal


# ---------- Level 1: subtotal ----------
def test_subtotal_normal():
    # Arrange
    price = 10_000
    quantity = 2
    # Act
    result = subtotal(price, quantity)
    # Assert
    assert result == 20_000


def test_subtotal_zero():
    assert subtotal(0, 3) == 0


def test_subtotal_negative():
    with pytest.raises(ValueError):
        subtotal(-100, 2)


# ---------- Level 2: final_total ----------
@pytest.mark.parametrize(
    "price, qty, discount, expected",
    [
        (10_000, 2, 0, 23_000),  # 정상: 배송비 부과
        (49_999, 1, 0, 52_999),  # 경계 직전: 배송비 부과
        (50_000, 1, 0, 50_000),  # 경계: 무료 배송
        (50_001, 1, 0, 50_001),  # 경계 직후: 무료 배송
        (10_000, 2, 10, 21_000),  # 할인 후 배송비
        (100_000, 1, 50, 50_000),  # 할인 후 정확히 경계
        (10_000, 2, 100, 0),  # 0원은 배송비 없음
    ],
)
def test_final_total(price, qty, discount, expected):
    assert final_total(price, qty, discount) == expected


def test_discount_below_zero():
    with pytest.raises(ValueError):
        final_total(10_000, 2, -1)


def test_discount_over_100():
    with pytest.raises(ValueError, match="invalid discount"):
        final_total(10_000, 2, 101)
