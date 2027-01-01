from gridmind.analytics.aneel import (
    get_summary_by_consumption_class_and_modality,
)


def main():
    results = get_summary_by_consumption_class_and_modality()

    print(
        "CLASSE | MODALIDADE | EMPREENDIMENTOS | "
        "POTENCIA (MW) | MEDIA (kW) | PARTICIPACAO (%)"
    )
    print("-" * 130)

    for item in results:
        print(
            f"{item['classe_consumo'][:22]:<22} | "
            f"{item['modalidade'][:30]:<30} | "
            f"{item['total_empreendimentos']:>12,} | "
            f"{item['potencia_total_mw']:>12,.2f} | "
            f"{item['potencia_media_kw']:>10,.2f} | "
            f"{item['participacao_percentual']:>15.4f}"
        )


if __name__ == "__main__":
    main()
