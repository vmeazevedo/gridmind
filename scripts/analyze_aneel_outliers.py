from gridmind.analytics.aneel import get_power_outlier_analysis


def main():
    result = get_power_outlier_analysis()

    print("\nDIAGNOSTICO DE OUTLIERS DE POTENCIA INSTALADA")
    print("=" * 100)

    print(f"Total de registros:       {result['total_registros']:>15,}")
    print(f"Registros validos:        {result['registros_validos']:>15,}")
    print(f"Registros invalidos:      {result['registros_invalidos']:>15,}")
    print(
        f"Potencias extremas:       "
        f"{result['total_potencias_extremas']:>15,}"
    )
    print(
        f"Limiar de potencia extrema: "
        f"{result['limite_extremo_kw']:>12,.2f} kW"
    )
    print(f"Metodo estatistico:       {result['metodo']}")
    print(f"Amostra minima por grupo: {result['min_group_size']}")

    print("\nRESULTADOS POR MODALIDADE E PORTE")
    print("-" * 130)
    print(
        f"{'MODALIDADE':<30} | "
        f"{'PORTE':<15} | "
        f"{'REGISTROS':>10} | "
        f"{'Q1 (kW)':>12} | "
        f"{'Q3 (kW)':>12} | "
        f"{'LIMITE (kW)':>13} | "
        f"{'OUTLIERS':>9} | "
        f"{'%':>8} | "
        f"{'EXTREMOS':>8}"
    )
    print("-" * 130)

    for item in result["grupos"]:
        q1 = (
            f"{item['q1_kw']:,.2f}"
            if item["q1_kw"] is not None else "N/A"
        )
        q3 = (
            f"{item['q3_kw']:,.2f}"
            if item["q3_kw"] is not None else "N/A"
        )
        limit = (
            f"{item['limite_superior_kw']:,.2f}"
            if item["limite_superior_kw"] is not None else "N/A"
        )
        percentage = (
            f"{item['outliers_percentual']:.2f}%"
            if item["outliers_percentual"] is not None else "N/A"
        )

        print(
            f"{item['modalidade'][:30]:<30} | "
            f"{item['porte'][:15]:<15} | "
            f"{item['total_empreendimentos']:>10,} | "
            f"{q1:>12} | "
            f"{q3:>12} | "
            f"{limit:>13} | "
            f"{item['total_outliers']:>9,} | "
            f"{percentage:>8} | "
            f"{item['total_potencias_extremas']:>8,}"
        )

    print("\nNOTAS METODOLOGICAS")
    print("-" * 100)
    print(
        "Outlier estatistico nao significa erro cadastral ou "
        "irregularidade regulatoria."
    )
    print(
        "O porte e derivado da potencia instalada; a segmentacao "
        "por porte e descritiva."
    )
    print(
        "Potencias extremas sao sinalizadas separadamente, "
        "sem classificacao automatica de irregularidade."
    )


if __name__ == "__main__":
    main()
