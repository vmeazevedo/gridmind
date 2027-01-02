from gridmind.analytics.aneel import get_summary_by_energy_source


def main():
    results = get_summary_by_energy_source()

    print(
        "FONTE | EMPREENDIMENTOS | POTENCIA (MW) | "
        "MEDIA (kW) | PARTICIPACAO (%)"
    )
    print("-" * 110)

    for item in results:
        print(
            f"{item['fonte_geracao'][:35]:<35} | "
            f"{item['total_empreendimentos']:>12,} | "
            f"{item['potencia_total_mw']:>12,.2f} | "
            f"{item['potencia_media_kw']:>10,.2f} | "
            f"{item['participacao_percentual']:>15.4f}"
        )


if __name__ == "__main__":
    main()
