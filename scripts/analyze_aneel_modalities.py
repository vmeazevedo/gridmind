from gridmind.analytics.aneel import get_summary_by_modality

for row in get_summary_by_modality():
    print(
        f"{row['modalidade']} | "
        f"{row['total_empreendimentos']:,} empreendimentos | "
        f"{row['potencia_total_mw']:,.2f} MW | "
        f"média {row['potencia_media_kw']:.2f} kW"
    )
