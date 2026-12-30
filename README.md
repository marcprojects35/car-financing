# car-financing

Calcula o custo real de financiar um carro em Python — não só o valor da
parcela que a loja mostra para você.

## O problema

A proposta vem resumida numa parcela: "48x de R$ 2.026,68". Esse número
esconde três coisas que decidem se a compra vale a pena: quanto você
paga no total acima do preço à vista, qual é o CET quando taxas de
assinatura e seguro entram na conta, e se em algum momento você deve
mais do que o carro vale — o risco de precisar vender no começo do
contrato e ainda sair devendo.

## Uso

```bash
python car_financing.py --price 90000 --down 27000 \
    --monthly-rate 1.49 --months 48 --fees 1500 --insurance-monthly 180
```

```text
Carro à vista:        R$ 90.000,00
Entrada:              R$ 27.000,00
Financiado:           R$ 63.000,00 em 48 meses
Parcela mensal:       R$ 2.026,68
Juros no período:     R$ 25.640,49
Custo total:          R$ 125.780,64
Acima do à vista:     R$ 35.780,64 (39,76%)
CET:                  27,62% ao ano
Carro vale no fim:    ~R$ 53.972,58 (estimativa)
Seu saldo nunca passa do valor estimado do carro.
```

- `--monthly-rate` é a taxa ao mês, do jeito que financiamento de
  veículo é cotado no Brasil. Taxa zero (promoção de montadora) é
  aceita e não quebra a conta.
- `--fees` são as taxas pagas na assinatura; `--insurance-monthly` é o
  seguro/proteção cobrado junto da parcela. Os dois entram no CET.
- `--depreciation-annual` (padrão: 12%) estima quanto o carro perde de
  valor por ano, para comparar saldo devedor x valor do carro mês a mês.
- `--json` devolve tudo estruturado, para você plugar na sua planilha ou
  comparar propostas lado a lado.

## Decisões técnicas

- **Parcela pela tabela Price, dinheiro em `Decimal`.** Financiamento de
  veículo no Brasil é parcela fixa; `float` em dinheiro acumula erro de
  centavo que vira divergência com o contrato. Aqui cada valor fecha ao
  centavo.
- **CET por fluxo de caixa, não pela taxa anunciada.** Você recebe o
  financiado menos as taxas de assinatura e devolve parcela + seguro
  todo mês; a taxa interna desse fluxo, anualizada, é o número que
  compara duas propostas de verdade. No exemplo: taxa anunciada de
  1,49% a.m. (19,42% a.a.) vira CET de 27,62% a.a. com taxas e seguro.
- **Saldo x valor do carro, mês a mês.** No começo do contrato a
  amortização é pequena (a maior parte da parcela é juro) e o carro
  desvaloriza rápido. Sem entrada, taxa de 1,99% a.m. e desvalorização
  de 20% a.a., você deve mais do que o carro vale até o mês 39. Com
  30% de entrada, isso nunca acontece. É a diferença entre poder vender
  o carro quando quiser e ficar preso ao contrato.
- **Sem dependências.** Só biblioteca padrão: você roda em qualquer
  máquina com Python 3.10+, sem instalar nada.

## Trade-off

A desvalorização é uma estimativa sua, não uma promessa: modelo, ano,
quilometragem e mercado mudam o valor real do carro, e nenhum cálculo
prevê isso. O que a ferramenta entrega é a estrutura da decisão — se
com a sua estimativa o saldo fica acima do valor por anos, o problema é
o desenho do financiamento (entrada pequena, prazo longo), não a
precisão da estimativa. Ajuste `--depreciation-annual` para o seu carro
e compare propostas pelo CET e pelo custo total, nunca pela parcela.

## Testes

```bash
python -m pytest test_car_financing.py -q
```

Cobrem parcela Price com valor conhecido, custo total com taxas e
seguro, taxa zero, CET acima da taxa nominal quando há taxas/seguro,
período devendo mais que o carro vale, entrada grande sem esse risco,
estimativa de desvalorização e entradas inválidas.
