from gridmind.analytics.aneel import (
    get_market_concentration_by_distributor,
)


def main():
    result = get_market_concentration_by_distributor()

    print("\nCONCENTRACAO DA POTENCIA INSTALADA POR DISTRIBUIDORA")
    print("=" * 75)

    print(f"Potencia total:       {result['potencia_total_mw']:>15,.2f} MW")
    print(f"Total distribuidoras: {result['total_distribuidoras']:>15,}")
    print(f"CR4:                  {result['cr4_percentual']:>14,.2f}%")
    print(f"CR10:                 {result['cr10_percentual']:>14,.2f}%")
    print(f"HHI:                  {result['hhi']:>15,.2f}")

    print("\nRANKING DAS 20 MAIORES DISTRIBUIDORAS")
    print("-" * 115)
    print(
        f"{'POS.':>4} | "
        f"{'CODIGO':<15} | "
        f"{'DISTRIBUIDORA':<40} | "
        f"{'POTENCIA (MW)':>15} | "
        f"{'PARTICIPACAO':>13}"
    )
    print("-" * 115)

    for item in result["ranking"][:20]:
        print(
            f"{item['posicao']:>4} | "
            f"{item['distribuidora_codigo'][:15]:<15} | "
            f"{item['distribuidora_nome'][:40]:<40} | "
            f"{item['potencia_total_mw']:>15,.2f} | "
            f"{item['participacao_percentual']:>12,.4f}%"
        )


if __name__ == "__main__":
    main()
