import json
import os

# caminho do arquivo de regras, relativo a este arquivo (funciona de qualquer pasta)
PASTA_DO_PROJETO = os.path.dirname(os.path.abspath(__file__))
CAMINHO_REGRAS = os.path.join(PASTA_DO_PROJETO, "base", "regras.json")


def carregar_regras(caminho=CAMINHO_REGRAS):
    with open(caminho, encoding="utf-8") as arquivo:
        dados = json.load(arquivo)
    return dados["regras"]


def avaliar_condicao(condicao, fatos):
    nome = condicao["fato"]
    op = condicao["op"]
    valor_regra = condicao["valor"]

    # fato ainda desconhecido: a condição não pode ser verdadeira
    if nome not in fatos:
        return False

    valor_fato = fatos[nome]

    if op == "==":
        return valor_fato == valor_regra
    if op == "!=":
        return valor_fato != valor_regra
    if op == "in":
        return valor_fato in valor_regra

    # comparações numéricas: se o fato não for número, a condição é falsa
    try:
        if op == ">":
            return valor_fato > valor_regra
        if op == ">=":
            return valor_fato >= valor_regra
        if op == "<":
            return valor_fato < valor_regra
        if op == "<=":
            return valor_fato <= valor_regra
    except TypeError:
        return False

    # operador escrito errado no JSON
    raise ValueError("Operador desconhecido: " + str(op))
