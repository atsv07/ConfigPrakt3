import sys
import argparse

from translator import Translator

class Interpreter:
    def __init__(self, bin_path):
        self.bin_path = bin_path
        # П.3: Объединенная память (массив). 
        # Размер взят с запасом под адресацию (17 бит = 131072)
        self.memory = [0] * 131072
        self.registers = [0] * 64
        self.pc = 0

    def load_program(self):
        with open(self.bin_path, "rb") as f:
            data = f.read()
        # Загружаем код в начало объединенной памяти
        for i, byte in enumerate(data):
            self.memory[i] = byte

    def run(self):
        self.load_program()
        
        while self.pc + 5 <= len(self.memory):
            # Читаем 5 байт из памяти
            word_bytes = self.memory[self.pc:self.pc+5]
            
            # Если встретили пустоту (нули), завершаем
            if all(b == 0 for b in word_bytes) and self.pc > 0:
                break

            # Склеиваем байты в little-endian
            word = int.from_bytes(bytes(word_bytes), "little")
            
            # П.4: Перевод в промежуточное представление (распаковка полей)
            A = word & 0xF
            entry = {"A": A}
            if A == 15:
                entry["B"] = (word >> 4) & 0x3F
                entry["C"] = (word >> 10) & 0x1FFFFFFF
            elif A == 13:
                entry["B"] = (word >> 4) & 0x3F
                entry["C"] = (word >> 10) & 0x3F
                entry["D"] = (word >> 16) & 0x3FF
            elif A in (5, 2):
                entry["B"] = (word >> 4) & 0x3F
                entry["C"] = (word >> 10) & 0x1FFFF
            else:
                raise ValueError(f"Неизвестная команда A={A} по адресу {self.pc}")

            # П.5: Выполнение команд
            if A == 15: # load_const
                self.registers[entry["B"]] = entry["C"]
            elif A == 13: # read_mem
                addr = self.registers[entry["B"]] + entry["D"]
                self.registers[entry["C"]] = self.memory[addr]
            elif A == 5: # write_mem
                self.memory[entry["C"]] = self.registers[entry["B"]]
            elif A == 2: # multiply
                self.registers[entry["B"]] = self.registers[entry["B"]] * self.memory[entry["C"]]

            self.pc += 5

    def dump(self, dump_path, start, end):
        # П.2: Выгрузка в XML
        with open(dump_path, "w", encoding="utf-8") as f:
            f.write("<memory>\n")
            for addr in range(start, end + 1):
                if addr < len(self.memory):
                    f.write(f'    <cell address="{addr}" value="{self.memory[addr]}" />\n')
            f.write("</memory>\n")


def main():
    parser = argparse.ArgumentParser(description="УВМ")
    # Для ассемблера (этапы 1 и 2)
    parser.add_argument("source", nargs="?", help="Исходник JSON")
    parser.add_argument("binary", nargs="?", help="Выходной BIN")
    parser.add_argument("--test", action="store_true", help="Вывод байтов")
    
    # Для интерпретатора (этап 3)
    parser.add_argument("--run", help="Путь к BIN для выполнения")
    parser.add_argument("--dump", help="Путь к XML для дампа памяти")
    parser.add_argument("--range", help="Диапазон адресов (например, 100:110)")

    args = parser.parse_args()

    # Запуск 3 этапа
    if args.run:
        if not args.dump or not args.range:
            print("Ошибка: нужны --dump и --range", file=sys.stderr)
            return 1
        
        try:
            start_addr, end_addr = map(int, args.range.split(':'))
        except ValueError:
            print("Ошибка: диапазон должен быть в формате START:END", file=sys.stderr)
            return 1

        interp = Interpreter(args.run)
        try:
            interp.run()
            interp.dump(args.dump, start_addr, end_addr)
            print("Выполнено успешно.")
        except Exception as e:
            print(f"Ошибка выполнения: {e}", file=sys.stderr)
            return 1
        return 0

    # Запуск 1 и 2 этапов
    if args.source and args.binary:
        translator = Translator(args.source)
        try:
            count = translator.assemble(args.binary, test_mode=args.test)
        except (ValueError, OSError) as e:
            print(f"Ошибка: {e}", file=sys.stderr)
            return 1
        print(f"Число команд: {count}")
        return 0

    parser.print_help()
    return 1

if __name__ == "__main__":
    sys.exit(main())