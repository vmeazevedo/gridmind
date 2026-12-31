from gridmind.ingestion.aneel import download_dataset, validate_dataset


def main():
    print("GridMind | ANEEL ingestion")
    print("-" * 40)

    file_path = download_dataset()
    print(f"Arquivo: {file_path}")

    result = validate_dataset(file_path)

    print(f"Registros: {result['row_count']:,}")
    print(f"Colunas: {result['column_count']}")
    print("Status: OK")


if __name__ == "__main__":
    main()
