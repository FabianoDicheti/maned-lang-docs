"""07_mockingbird.py - The mockingbird, where it CAN be written.

Maned refuses the mockingbird (see refused/07_mockingbird.mnd): its values are
integer tensors, never functions, so nothing can be applied to itself. Python
has functions as values, so here M can be written - and this file shows what
it costs. Standard library only:

    python3 07_mockingbird.py
"""

# --- The mockingbird: M x = x x ------------------------------------------------
I = lambda x: x                        # identity
M = lambda x: x(x)                     # mockingbird: answer as x would answer x


# --- The sage bird, built from the mockingbird's trick ------------------------
# Y f = (λx. f (x x)) (λx. f (x x))  - each x x is M in disguise.
Y = lambda f: (lambda x: f(x(x)))(lambda x: f(x(x)))

# Z: the same, with x x wrapped in a promise (λv. x x v).
Z = lambda f: (lambda x: f(lambda v: x(x)(v)))(lambda x: f(lambda v: x(x)(v)))


# A recipe with a hole: "factorial, if someone hands me factorial".
def fact_step(rec):
    return lambda n: 1 if n == 0 else n * rec(n - 1)


# --- Church numerals and booleans, to make the IF a function too ----------------
TRUE = lambda a: lambda b: a           # kestrel
FALSE = lambda a: lambda b: b          # kite
IF = lambda c: lambda a: lambda b: c(a)(b)                    # strict: a and b computed first
LAZY_IF = lambda c: lambda a: lambda b: c(a)(b)()             # a and b are thunks
ZERO = lambda f: lambda x: x
SUCC = lambda n: lambda f: lambda x: f(n(f)(x))
MUL = lambda m: lambda n: lambda f: m(n(f))
IS_ZERO = lambda n: n(lambda _: FALSE)(TRUE)
PRED = lambda n: lambda f: lambda x: n(lambda g: lambda h: h(g(f)))(lambda _: x)(lambda u: u)
to_int = lambda n: n(lambda k: k + 1)(0)
ONE = SUCC(ZERO)


def church(k):
    n = ZERO
    for _ in range(k):
        n = SUCC(n)
    return n


# Factorial on Church numerals, with the IF as an ordinary function...
strict_fact_step = lambda rec: lambda n: IF(IS_ZERO(n))(ONE)(MUL(n)(rec(PRED(n))))
# ...and with both branches wrapped in thunks.
lazy_fact_step = lambda rec: lambda n: LAZY_IF(IS_ZERO(n))(lambda: ONE)(lambda: MUL(n)(rec(PRED(n))))


def show(code):
    try:
        result = repr(eval(code))
    except RecursionError:
        result = "RecursionError (it never stops)"
    print(f"{code:<40} -> {result}")


if __name__ == "__main__":
    print("# 1. the mockingbird")
    show("M(I) is I")
    show("M(M)")
    print("# 2. the sage bird, under Python's strict evaluation")
    show("Y(fact_step)(5)")
    show("Z(fact_step)(5)")
    show("[Z(fact_step)(n) for n in range(7)]")
    print("# 3. Z again, but the IF is a function too")
    show("to_int(Z(strict_fact_step)(church(5)))")
    show("to_int(Z(lazy_fact_step)(church(5)))")
