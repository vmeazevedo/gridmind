from gridmind.analytics.aneel import get_summary_by_distributor


def main():
    results = get_summary_by_distributor()

    print("CODIGO | DISTRIBUIDORA | EMPREENDIMENTOS | POTENCIA (MW) | MEDIA (kW)")
    print("-" * 115)

    for item in results:
        codigo = item["distribuidora_codigo"] or "NAO_INFORMADO"
        nome = item["distribuidora_nome"] or "NAO_INFORMADO"

        print(
            f"{codigo[:20]:<20} | "
            f"{nome[:40]:<40} | "
            f"{item['total_empreendimentos']:>12,} | "
            f"{item['potencia_total_mw']:>12,.2f} | "
            f"{item['potencia_media_kw']:>10,.2f}"
        )


if __name__ == "__main__":
    main()
