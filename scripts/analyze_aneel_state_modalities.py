from gridmind.analytics.aneel import get_summary_by_state_and_modality


def main():
    results = get_summary_by_state_and_modality()

    current_state = None

    print("UF | MODALIDADE | EMPREENDIMENTOS | POTENCIA (MW) | MEDIA (kW)")
    print("-" * 85)

    for item in results:
        if item["uf"] != current_state:
            current_state = item["uf"]
            print(f"\n{current_state}")

        print(
            f"  {item['modalidade']:<25} | "
            f"{item['total_empreendimentos']:>10,} | "
            f"{item['potencia_total_mw']:>12,.2f} | "
            f"{item['potencia_media_kw']:>10,.2f}"
        )


if __name__ == "__main__":
    main()
