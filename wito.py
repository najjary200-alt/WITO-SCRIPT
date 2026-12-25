
from pathlib import Path
import shlex


class WITO:
    def __init__(self):
        self.version = "2.0.0"
        self.variables = {}
        self.functions = {}
        self.call_depth = 0
        self.max_call_depth = 50

    def value(self, raw):
        parts = shlex.split(raw)

        if len(parts) != 1:
            raise ValueError(f"Invalid value: {raw}")

        item = parts[0]

        if item == "yes":
            return True
        if item == "no":
            return False

        if item in self.variables:
            return self.variables[item]

        try:
            return float(item) if "." in item else int(item)
        except ValueError:
            if raw.startswith('"') or raw.startswith("'"):
                return item
            raise ValueError(f"Unknown value: {item}")

    def condition(self, expression):
        parts = shlex.split(expression)

        if len(parts) != 3:
            raise SyntaxError("Invalid condition")

        left, operator, right = parts
        a = self.value(left)
        b = self.value(right)

        operations = {
            "==": lambda: a == b,
            "!=": lambda: a != b,
            ">": lambda: a > b,
            "<": lambda: a < b,
            ">=": lambda: a >= b,
            "<=": lambda: a <= b
        }

        if operator not in operations:
            raise SyntaxError("Unknown operator")

        return operations[operator]()

    def parse_block(self, lines, index=0, stops=None):
        if stops is None:
            stops = []

        nodes = []

        while index < len(lines):
            line = lines[index].strip()
            index += 1

            if not line or line.startswith("note "):
                continue

            if line in stops:
                return nodes, index, line

            if line.startswith("vek "):
                name = line[4:].strip()

                if not name:
                    raise SyntaxError("Function name missing")

                body, index, ending = self.parse_block(
                    lines, index, ["end"]
                )

                if ending != "end":
                    raise SyntaxError("Missing end for function")

                nodes.append(("function", name, body))
                continue

            if line.startswith("if "):
                expression = line[3:].strip()

                true_body, index, ending = self.parse_block(
                    lines, index, ["else", "end"]
                )

                false_body = []

                if ending == "else":
                    false_body, index, ending = self.parse_block(
                        lines, index, ["end"]
                    )

                if ending != "end":
                    raise SyntaxError("Missing end for if")

                nodes.append((
                    "if",
                    expression,
                    true_body,
                    false_body
                ))
                continue

            if line == "else" or line == "end":
                raise SyntaxError(f"Unexpected {line}")

            nodes.append(("command", line))

        if stops:
            raise SyntaxError("Missing end")

        return nodes, index, None

    def execute(self, nodes):
        if self.call_depth >= self.max_call_depth:
            raise RuntimeError("Maximum function depth reached")

        self.call_depth += 1

        try:
            for node in nodes:

                if node[0] == "function":
                    self.functions[node[1]] = node[2]
                    continue

                if node[0] == "if":
                    _, expression, true_body, false_body = node

                    if self.condition(expression):
                        self.execute(true_body)
                    else:
                        self.execute(false_body)

                    continue

                line = node[1]

                if line.startswith("zen "):
                    argument = line[4:].strip()

                    if not argument:
                        raise SyntaxError("Invalid zen command")

                    print(self.value(argument))

                elif line.startswith("var "):
                    parts = line[4:].split("=", 1)

                    if len(parts) != 2:
                        raise SyntaxError("Use: var name = value")

                    name = parts[0].strip()
                    raw = parts[1].strip()

                    if not name.isidentifier():
                        raise SyntaxError("Invalid variable name")

                    self.variables[name] = self.value(raw)

                elif line.startswith("run "):
                    name = line[4:].strip()

                    if name not in self.functions:
                        raise NameError(f"Function not found: {name}")

                    self.execute(self.functions[name])

                else:
                    raise SyntaxError(f"Unknown command: {line}")

        finally:
            self.call_depth -= 1

    def run(self, filename="main.wito"):
        path = Path(__file__).parent / filename

        if not path.exists():
            print("[WITO ERROR] Program not found")
            return

        print(f"[WITO ENGINE] Version {self.version}")
        print("[WITO ENGINE] Starting...")

        try:
            lines = path.read_text(encoding="utf-8").splitlines()

            program, _, _ = self.parse_block(lines)
            self.execute(program)

            print("[WITO ENGINE] Execution completed")

        except Exception as error:
            print(f"[WITO ERROR] {error}")


if __name__ == "__main__":
    WITO().run()
