import pathlib
code = pathlib.Path("tests/test_m4_payments.py").read_text(encoding="utf-8")
code = code.replace("9600000015a", "9600000155").replace("9600000027a", "9600000277")
pathlib.Path("tests/test_m4_payments.py").write_text(code, encoding="utf-8")
print("patched", code.count("9600000155"), code.count("9600000277"))
