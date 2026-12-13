import json


class Translator:
    # Коды команд (поле A)
    COMMANDS = {"load_const": 15, "read_mem": 13, "write_mem": 5, "multiply": 2}

    # Какие поля JSON соответствуют B, C, D для каждой команды
    FIELDS = {
        "load_const": ["register", "value"],        # B, C
        "read_mem": ["base", "dest", "offset"],     # B, C, D
        "write_mem": ["register", "address"],       # B, C
        "multiply": ["register", "address"],        # B, C
    }

    # Максимальные значения полей B, C, D (битовые диапазоны из спецификации);
    # None -- поле у этой команды отсутствует
    LIMITS = {
        "load_const": (63, 2**29 - 1, None),
        "read_mem": (63, 63, 1023),
        "write_mem": (63, 2**17 - 1, None),
        "multiply": (63, 2**17 - 1, None),
    }

    def __init__(self, source_path):
        self.source_path = source_path
        self.ir = []
        self.code = b""

    def translate(self):
        with open(self.source_path, encoding="utf-8") as f:
            program = json.load(f)

        if not isinstance(program, list):
            raise ValueError("Программа должна быть JSON-массивом команд")

        for i, cmd in enumerate(program):
            name = cmd.get("command")
            if name not in self.COMMANDS:
                raise ValueError(f"Команда #{i}: неизвестная команда {name!r}")

            entry = {"A": self.COMMANDS[name]}
            for field, key in zip("BCD", self.FIELDS[name]):
                if key not in cmd:
                    raise ValueError(f"Команда #{i} ({name}): отсутствует поле {key!r}")
                entry[field] = cmd[key]

            self._check(name, entry)
            self.ir.append(entry)

        return self.ir

    @classmethod
    def _check(cls, name, entry):
        for field, limit in zip("BCD", cls.LIMITS[name]):
            if field not in entry or limit is None:
                continue

            value = entry[field]
            if not isinstance(value, int) or isinstance(value, bool):
                raise ValueError(f"{name}: поле {field} = {value!r} -- не целое число")

            if value < 0 or value > limit:
                raise ValueError(
                    f"{name}: поле {field} = {value} вне диапазона [0, {limit}]"
                )

    def to_bytes(self):
        # Каждая команда упаковывается в 5 байт (little-endian)
        self.code = b"".join(self._pack(entry) for entry in self.ir)
        return self.code

    @staticmethod
    def _pack(entry):
        num = (
            entry["A"]
            | (entry["B"] << 4)
            | (entry["C"] << 10)
            | (entry.get("D", 0) << 16)
        )
        return num.to_bytes(5, "little")

    def save_ir(self, result_path):
        with open(result_path, "w", encoding="utf-8") as f:
            json.dump(self.ir, f, ensure_ascii=False, indent=4)

    def assemble(self, result_path, test_mode=False):
        self.translate()
        self.to_bytes()
        
        with open(result_path, "wb") as f:
            f.write(self.code)
            
        if test_mode:
            for entry in self.ir:
                 parts = [f"{k}={entry[k]}" for k in "ABCD" if k in entry]
                 print("(" + ", ".join(parts) + ")")
        return len(self.ir)
