import sys

from translator import Translator


def main(argv):
    if len(argv) < 3:
        print(
            f"Использование: {argv[0]} <исходник.json> <результат> [--test]",
            file=sys.stderr,
        )

        return 1

    source_path, result_path = argv[1], argv[2]
    test_mode = "--test" in argv[3:]

    translator = Translator(source_path)
    try:
        count = translator.assemble(result_path, test_mode=test_mode)
    except (ValueError, OSError) as e:
        print(f"Ошибка: {e}", file=sys.stderr)

        return 1
    
    print(f"Число команд: {count}")

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))