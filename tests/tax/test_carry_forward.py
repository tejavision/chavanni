"""The loss left to carry forward after the year's set-off (issue #197).

Hand-derived from the Act's order: a short-term loss can use any gain of the year, a long-term
loss only long-term gains (s.70, s.74), so a long-term loss that finds nothing to use is carried
forward even when short-term gains were taxed in the same year.
"""

from __future__ import annotations

from decimal import Decimal

from chavanni.core.tax.gains import _set_off

ZERO = Decimal("0")
NO_EXEMPTION = Decimal("0")


def _groups(**kwargs: str) -> dict:
    """(bucket, rate) -> gain, written the way `_gain_groups` hands them to `_set_off`."""
    out: dict = {}
    for key, value in kwargs.items():
        bucket, _, rate = key.partition("_")
        out[(bucket, None if rate == "" else Decimal(rate))] = Decimal(value)
    return out


def test_short_term_loss_absorbed_leaves_the_remainder() -> None:
    """The issue's example: 8,000 short-term loss against 5,800 of 112A and 125 of slab."""
    so = _set_off(
        _groups(SLAB="125", **{"112A_12.5": "5800", "111A_10": "-8000"}),
        Decimal("125000"),
    )
    assert so.short_loss_left == Decimal("2075")
    assert so.long_loss_left == ZERO


def test_loss_covered_by_gains_leaves_nothing() -> None:
    so = _set_off(_groups(**{"111A_15": "10000", "SLAB": "-4000"}), NO_EXEMPTION)
    assert so.short_loss_left == ZERO
    assert so.long_loss_left == ZERO


def test_long_term_loss_cannot_use_a_short_term_gain() -> None:
    """A 5,000 long-term loss stays whole against a 2,000 short-term gain (s.74)."""
    so = _set_off(_groups(**{"112A_12.5": "-5000", "111A_15": "2000"}), Decimal("125000"))
    assert so.long_loss_left == Decimal("5000")
    assert so.short_loss_left == ZERO


def test_short_term_loss_uses_a_long_term_gain_before_it_is_carried_forward() -> None:
    """A short-term loss may use a long-term gain, so it is not carried forward while one stands."""
    so = _set_off(_groups(**{"112_12.5": "3000", "111A_15": "-3000"}), Decimal("125000"))
    assert so.short_loss_left == ZERO
    assert so.long_loss_left == ZERO


def test_a_year_of_losses_only_carries_both_terms() -> None:
    so = _set_off(_groups(**{"111A_15": "-1000", "112A_12.5": "-2000"}), Decimal("125000"))
    assert so.short_loss_left == Decimal("1000")
    assert so.long_loss_left == Decimal("2000")


def test_no_losses_carry_nothing() -> None:
    so = _set_off(_groups(**{"111A_15": "1000", "112A_12.5": "2000"}), Decimal("125000"))
    assert so.short_loss_left == ZERO
    assert so.long_loss_left == ZERO
