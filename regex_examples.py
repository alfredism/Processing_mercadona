# examples
import re
tests = ["12,34", "123", "1KAKI", "12,34kg", "0.75", "abc", "123."]
for s in tests:
    m1 = re.match(r"^\d+,\d+$", s)          # strict importe with comma
    m2 = re.match(r"^(\d+)(.*)", s)         # leading digits + remainder
    print(s, "-> strict:", bool(m1), "   leading:", bool(m2), end="")
    if m2:
        print("  groups:", m2.group(1), repr(m2.group(2)))
    else:
        print()