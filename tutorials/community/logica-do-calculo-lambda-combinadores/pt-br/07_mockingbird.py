"""07_mockingbird.py - O mockingbird, onde ele PODE ser escrito.

O Maned recusa o mockingbird (ver recusados/07_mockingbird.mnd): os valores
dele sao tensores de inteiros, nunca funcoes, entao nada pode ser aplicado a
si mesmo. Em Python funcoes sao valores, entao aqui o M pode ser escrito - e
este arquivo mostra quanto isso custa. So biblioteca padrao:

    python3 07_mockingbird.py
"""

# --- O mockingbird: M x = x x ----------------------------------------------------
I = lambda x: x                        # identidade
M = lambda x: x(x)                     # mockingbird: responde o que x responderia a x


# --- O sage bird, montado com o truque do mockingbird ------------------------
# Y f = (λx. f (x x)) (λx. f (x x))  - cada x x e um M disfarcado.
Y = lambda f: (lambda x: f(x(x)))(lambda x: f(x(x)))

# Z: o mesmo, com x x embrulhado numa promessa (λv. x x v).
Z = lambda f: (lambda x: f(lambda v: x(x)(v)))(lambda x: f(lambda v: x(x)(v)))


# Uma receita com um buraco: "fatorial, se alguem me entregar o fatorial".
def fat_passo(rec):
    return lambda n: 1 if n == 0 else n * rec(n - 1)


# --- Numerais e booleanos de Church, para o IF tambem ser uma funcao ------------
TRUE = lambda a: lambda b: a           # kestrel
FALSE = lambda a: lambda b: b          # kite
IF = lambda c: lambda a: lambda b: c(a)(b)                    # estrito: a e b calculados antes
LAZY_IF = lambda c: lambda a: lambda b: c(a)(b)()             # a e b sao "thunks"
ZERO = lambda f: lambda x: x
SUCC = lambda n: lambda f: lambda x: f(n(f)(x))
MUL = lambda m: lambda n: lambda f: m(n(f))
IS_ZERO = lambda n: n(lambda _: FALSE)(TRUE)
PRED = lambda n: lambda f: lambda x: n(lambda g: lambda h: h(g(f)))(lambda _: x)(lambda u: u)
para_int = lambda n: n(lambda k: k + 1)(0)
UM = SUCC(ZERO)


def church(k):
    n = ZERO
    for _ in range(k):
        n = SUCC(n)
    return n


# Fatorial com numerais de Church, com o IF como funcao comum...
fat_passo_estrito = lambda rec: lambda n: IF(IS_ZERO(n))(UM)(MUL(n)(rec(PRED(n))))
# ...e com os dois ramos embrulhados em thunks.
fat_passo_preguicoso = lambda rec: lambda n: LAZY_IF(IS_ZERO(n))(lambda: UM)(lambda: MUL(n)(rec(PRED(n))))


def mostra(codigo):
    try:
        resultado = repr(eval(codigo))
    except RecursionError:
        resultado = "RecursionError (nunca termina)"
    print(f"{codigo:<44} -> {resultado}")


if __name__ == "__main__":
    print("# 1. o mockingbird")
    mostra("M(I) is I")
    mostra("M(M)")
    print("# 2. o sage bird, com a avaliacao estrita do Python")
    mostra("Y(fat_passo)(5)")
    mostra("Z(fat_passo)(5)")
    mostra("[Z(fat_passo)(n) for n in range(7)]")
    print("# 3. o Z de novo, mas o IF tambem e uma funcao")
    mostra("para_int(Z(fat_passo_estrito)(church(5)))")
    mostra("para_int(Z(fat_passo_preguicoso)(church(5)))")
