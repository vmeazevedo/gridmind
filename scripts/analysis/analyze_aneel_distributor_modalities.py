from gridmind.analytics.aneel import (
    get_summary_by_distributor_and_modality,
)


def main():
    results = get_summary_by_distributor_and_modality()

    print(
        f"{'CODIGO':<12} | {'DISTRIBUIDORA':<35} | {'MODALIDADE':<25} | "
        f"{'EMPREENDIMENTOS':>15} | {'POTENCIA (MW)':>14} | "
        f"{'MEDIA (kW)':>12} | {'PARTICIPACAO (%)':>16}"
    )
    print("-" * 145)

    for item in results:
        print(
            f"{item['distribuidora_codigo']:<12} | "
            f"{item['distribuidora_nome'][:35]:<35} | "
            f"{item['modalidade'][:25]:<25} | "
            f"{item['total_empreendimentos']:>15,} | "
            f"{item['potencia_total_mw']:>14,.2f} | "
            f"{item['potencia_media_kw']:>12,.2f} | "
            f"{item['participacao_percentual']:>16.4f}"
        )


if __name__ == "__main__":
    main()
