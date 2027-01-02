from gridmind.analytics.aneel import get_national_summary


def main():
    summary = get_national_summary()

    print("\nGridMind | ANEEL National Summary")
    print("=" * 42)

    print(f"Empreendimentos:       {summary['total_empreendimentos']:,}")
    print(f"Potência instalada:    {summary['potencia_total_mw']:,.2f} MW")
    print(f"Potência média:        {summary['potencia_media_kw']:,.2f} kW")
    print(f"Municípios:            {summary['municipios']:,}")
    print(f"Estados:               {summary['estados']}")
    print(f"Distribuidoras:        {summary['distribuidoras']}")

    print("=" * 42)


if __name__ == "__main__":
    main()
