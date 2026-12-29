"""Guvenli hesap makinesi (eval kullanmaz).
Kullanim:  python hesap.py "12,5 * (3 + 4)"
"""
import ast
import math
import operator
import re
import sys

ISLEMLER = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}
ISLEVLER = {"karekok": math.sqrt, "sqrt": math.sqrt, "abs": abs, "round": round,
            "log": math.log, "sin": math.sin, "cos": math.cos}


def _coz(dugum):
    if isinstance(dugum, ast.Constant) and type(dugum.value) in (int, float):
        return dugum.value
    if isinstance(dugum, ast.BinOp) and type(dugum.op) in ISLEMLER:
        a, b = _coz(dugum.left), _coz(dugum.right)
        # dev sayilar programi kilitlemesin
        if isinstance(dugum.op, ast.Pow) and (abs(a) > 1e6 or abs(b) > 100):
            raise ValueError("us cok buyuk")
        return ISLEMLER[type(dugum.op)](a, b)
    if isinstance(dugum, ast.UnaryOp) and type(dugum.op) in ISLEMLER:
        return ISLEMLER[type(dugum.op)](_coz(dugum.operand))
    if isinstance(dugum, ast.Call) and isinstance(dugum.func, ast.Name) and dugum.func.id in ISLEVLER:
        return ISLEVLER[dugum.func.id](*[_coz(x) for x in dugum.args])
    raise ValueError("desteklenmeyen ifade")


def hesapla(ifade: str):
    if len(ifade) > 200:
        raise ValueError("ifade cok uzun")
    ifade = re.sub(r"(\d),(\d)", r"\1.\2", ifade)  # 12,5 -> 12.5
    ifade = ifade.replace("^", "**").replace("×", "*").replace("÷", "/")
    return _coz(ast.parse(ifade.strip(), mode="eval").body)


if __name__ == "__main__":
    print(hesapla(" ".join(sys.argv[1:])))
