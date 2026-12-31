from gridmind.transformation.aneel import (
    transform_dataset,
    validate_processed_dataset,
)


def main():
    print("GridMind | ANEEL transformation")
    print("-" * 40)

    file_path = transform_dataset()
    print(f"Arquivo: {file_path}")

    result = validate_processed_dataset(file_path)

    print(f"Registros: {result['row_count']:,}")
    print(f"Empreendimentos únicos: {result['empreendimentos_unicos']:,}")
    print(f"Colunas: {result['column_count']}")
    print(f"Status: {result['status']}")


if __name__ == "__main__":
    main()
