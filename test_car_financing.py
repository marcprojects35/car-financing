from decimal import Decimal

import pytest

from car_financing import main, simulate


def test_price_installment_known_value():
    # 63.000 a 1,49% a.m. em 48 meses (Price) = 1.846,68 sem seguro.
    r = simulate(Decimal("90000"), Decimal("27000"), Decimal("1.49"), 48)
    assert r.financed == "63000.00"
    assert r.monthly_installment == "1846.68"
    assert r.total_installments == "88640.64"


def test_total_cost_counts_down_fees_and_insurance():
    r = simulate(
        Decimal("90000"), Decimal("27000"), Decimal("1.49"), 48,
        fees=Decimal("1500"), insurance_monthly=Decimal("180"),
    )
    assert r.monthly_installment == "2026.68"
    assert r.total_cost == "125780.64"  # 27.000 + 1.500 + 48 x 2.026,68
    assert r.extra_over_cash_price == "35780.64"


def test_zero_rate_promotion_does_not_divide_by_zero():
    r = simulate(Decimal("60000"), Decimal("30000"), Decimal("0"), 24)
    assert r.monthly_installment == "1250.00"
    assert r.total_interest == "0.00"
    assert r.extra_over_cash_price == "0.00"


def test_fees_and_insurance_raise_cet_above_nominal_rate():
    plain = simulate(Decimal("90000"), Decimal("27000"), Decimal("1.49"), 48)
    loaded = simulate(
        Decimal("90000"), Decimal("27000"), Decimal("1.49"), 48,
        fees=Decimal("1500"), insurance_monthly=Decimal("180"),
    )
    # 1,49% a.m. = 19,42% a.a. efetivo; com taxas/seguro o CET passa disso.
    assert Decimal(plain.cet_annual_percent) == Decimal("19.42")
    assert Decimal(loaded.cet_annual_percent) > Decimal(plain.cet_annual_percent)


def test_no_down_payment_stays_underwater_for_a_while():
    # Sem entrada, taxa alta e desvalorização forte: o saldo passa anos
    # acima do valor do carro.
    r = simulate(Decimal("90000"), Decimal("0"), Decimal("1.99"), 60,
                 depreciation_annual_percent=Decimal("20"))
    assert r.underwater_until_month == 39


def test_big_down_payment_never_underwater():
    r = simulate(Decimal("90000"), Decimal("45000"), Decimal("1.49"), 48)
    assert r.underwater_until_month is None


def test_depreciation_estimate_at_end():
    # 90.000 desvalorizando 12% a.a. por 4 anos = 90.000 x 0,88^4.
    r = simulate(Decimal("90000"), Decimal("27000"), Decimal("1.49"), 48)
    assert r.estimated_car_value_at_end == "53972.58"


def test_invalid_inputs_raise():
    with pytest.raises(ValueError):
        simulate(Decimal("90000"), Decimal("90000"), Decimal("1.49"), 48)
    with pytest.raises(ValueError):
        simulate(Decimal("90000"), Decimal("0"), Decimal("-1"), 48)
    with pytest.raises(ValueError):
        simulate(Decimal("90000"), Decimal("0"), Decimal("1.49"), 0)


def test_cli_json_and_error_exit(capsys):
    assert main(["--price", "90000", "--down", "27000",
                 "--monthly-rate", "1.49", "--months", "48", "--json"]) == 0
    assert '"monthly_installment": "1846.68"' in capsys.readouterr().out
    assert main(["--price", "90000", "--down", "90000",
                 "--monthly-rate", "1.49", "--months", "48"]) == 2
