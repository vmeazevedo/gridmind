from gridmind.analytics.aneel import (
    get_summary_by_state_and_consumption_class,
)


def main():
    results = get_summary_by_state_and_consumption_class()

    print(
        f"{'UF':<5} | {'CLASSE':<25} | {'EMPREENDIMENTOS':>15} | "
        f"{'POTENCIA (MW)':>14} | {'MEDIA (kW)':>12} | {'PARTICIPACAO (%)':>16}"
    )
    print("-" * 110)

    for item in results:
        print(
            f"{item['uf']:<5} | "
            f"{item['classe_consumo']:<25} | "
            f"{item['total_empreendimentos']:>15,} | "
            f"{item['potencia_total_mw']:>14,.2f} | "
            f"{item['potencia_media_kw']:>12,.2f} | "
            f"{item['participacao_percentual']:>16.4f}"
        )


if __name__ == "__main__":
    main()
