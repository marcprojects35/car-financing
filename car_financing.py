#!/usr/bin/env python3
"""Custo real de financiar um carro — não só o valor da parcela.

A parcela é o número que a loja mostra. O que decide a compra é outro:
quanto você paga no total acima do preço à vista, qual é o CET quando
taxas e seguro entram na conta, e em que mês você deixa de dever mais
do que o carro vale (o saldo cai devagar no começo; o carro desvaloriza
rápido). Somente biblioteca padrão. Valores em Decimal, ao centavo.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENT = Decimal("0.01")


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass
class CarFinancingResult:
    price: str
    down_payment: str
    financed: str
    monthly_installment: str
    total_installments: str
    total_cost: str
    extra_over_cash_price: str
    extra_over_cash_percent: str
    total_interest: str
    cet_annual_percent: str
    estimated_car_value_at_end: str
    underwater_until_month: int | None
    months: int


def _irr(cashflows: list[float]) -> float | None:
    """Taxa interna por bisseção; None se não houver troca de sinal."""

    def npv(rate: float) -> float:
        return sum(cf / (1.0 + rate) ** i for i, cf in enumerate(cashflows))

    lo, hi = -0.9, 10.0
    if npv(lo) * npv(hi) > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        if npv(lo) * npv(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def simulate(
    price: Decimal,
    down_payment: Decimal,
    monthly_rate_percent: Decimal,
    months: int,
    fees: Decimal = Decimal("0"),
    insurance_monthly: Decimal = Decimal("0"),
    depreciation_annual_percent: Decimal = Decimal("12"),
) -> CarFinancingResult:
    if price <= 0:
        raise ValueError("preço do carro deve ser positivo")
    if not (Decimal("0") <= down_payment < price):
        raise ValueError("entrada deve ser menor que o preço do carro")
    if months <= 0:
        raise ValueError("prazo deve ser positivo")
    if monthly_rate_percent < 0:
        raise ValueError("taxa não pode ser negativa")
    if fees < 0 or insurance_monthly < 0:
        raise ValueError("taxas e seguro não podem ser negativos")
    if not (Decimal("0") <= depreciation_annual_percent < Decimal("100")):
        raise ValueError("desvalorização anual deve ficar entre 0% e 100%")

    financed = price - down_payment
    rate = monthly_rate_percent / 100
    # Tabela Price: parcela fixa. Taxa zero é caso real (promoção de
    # montadora) e não pode virar divisão por zero.
    if rate > 0:
        base_installment = financed * rate / (1 - (1 + rate) ** (-months))
    else:
        base_installment = financed / months
    installment = money(base_installment + insurance_monthly)

    balance = financed
    total_interest = Decimal("0")
    # CET: você recebe o financiado menos as taxas pagas na assinatura e
    # devolve parcela + seguro todo mês. É essa taxa que compara propostas.
    cashflows: list[float] = [float(financed - fees)]
    monthly_depreciation = 1.0 - (1.0 - float(depreciation_annual_percent) / 100.0) ** (1.0 / 12.0)
    car_value = float(price)
    underwater_until: int | None = None

    for month in range(1, months + 1):
        interest = balance * rate
        total_interest += interest
        amortization = min(base_installment - interest, balance)
        if month == months:
            amortization = balance
        balance -= amortization
        cashflows.append(-float(installment))
        car_value *= 1.0 - monthly_depreciation
        # Dever mais que o carro vale não é erro: é o risco de precisar
        # vender (ou bater) no começo do contrato e ainda sair devendo.
        if float(balance) > car_value:
            underwater_until = month

    cet_monthly = _irr(cashflows)
    cet_annual = (1.0 + cet_monthly) ** 12 - 1.0 if cet_monthly is not None else 0.0
    total_installments = money(installment * months)
    total_cost = money(down_payment + fees + total_installments)
    extra = money(total_cost - price)

    return CarFinancingResult(
        price=str(money(price)),
        down_payment=str(money(down_payment)),
        financed=str(money(financed)),
        monthly_installment=str(installment),
        total_installments=str(total_installments),
        total_cost=str(total_cost),
        extra_over_cash_price=str(extra),
        extra_over_cash_percent=f"{(extra / price * 100):.2f}",
        total_interest=str(money(total_interest)),
        cet_annual_percent=f"{cet_annual * 100:.2f}",
        estimated_car_value_at_end=str(money(Decimal(str(car_value)))),
        underwater_until_month=underwater_until,
        months=months,
    )


def _decimal(text: str) -> Decimal:
    try:
        return Decimal(text.replace(",", "."))
    except InvalidOperation:
        raise argparse.ArgumentTypeError(f"número inválido: {text!r}") from None


def _brl(value: str) -> str:
    return f"R$ {Decimal(value):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Custo real de financiar um carro: total, CET e saldo x valor do carro."
    )
    parser.add_argument("--price", type=_decimal, required=True, help="preço à vista do carro")
    parser.add_argument("--down", type=_decimal, default=Decimal("0"), help="entrada (padrão: 0)")
    parser.add_argument("--monthly-rate", type=_decimal, required=True,
                        help="taxa de juros ao mês, em %% (ex.: 1.49)")
    parser.add_argument("--months", type=int, required=True, help="prazo em meses")
    parser.add_argument("--fees", type=_decimal, default=Decimal("0"),
                        help="taxas pagas na assinatura (cadastro, avaliação etc.)")
    parser.add_argument("--insurance-monthly", type=_decimal, default=Decimal("0"),
                        help="seguro/proteção cobrado junto da parcela, por mês")
    parser.add_argument("--depreciation-annual", type=_decimal, default=Decimal("12"),
                        help="desvalorização estimada do carro, %% ao ano (padrão: 12)")
    parser.add_argument("--json", action="store_true", help="saída em JSON")
    args = parser.parse_args(argv)

    try:
        result = simulate(
            price=args.price,
            down_payment=args.down,
            monthly_rate_percent=args.monthly_rate,
            months=args.months,
            fees=args.fees,
            insurance_monthly=args.insurance_monthly,
            depreciation_annual_percent=args.depreciation_annual,
        )
    except ValueError as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(asdict(result), ensure_ascii=False, indent=2))
        return 0

    print(f"Carro à vista:        {_brl(result.price)}")
    print(f"Entrada:              {_brl(result.down_payment)}")
    print(f"Financiado:           {_brl(result.financed)} em {result.months} meses")
    print(f"Parcela mensal:       {_brl(result.monthly_installment)}")
    print(f"Juros no período:     {_brl(result.total_interest)}")
    print(f"Custo total:          {_brl(result.total_cost)}")
    print(f"Acima do à vista:     {_brl(result.extra_over_cash_price)} "
          f"({result.extra_over_cash_percent.replace('.', ',')}%)")
    print(f"CET:                  {result.cet_annual_percent.replace('.', ',')}% ao ano")
    print(f"Carro vale no fim:    ~{_brl(result.estimated_car_value_at_end)} (estimativa)")
    if result.underwater_until_month:
        print(f"Você deve mais do que o carro vale até o mês "
              f"{result.underwater_until_month}.")
    else:
        print("Seu saldo nunca passa do valor estimado do carro.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
