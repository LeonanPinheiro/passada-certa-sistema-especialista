import json
import os

# caminho do arquivo de regras, relativo a este arquivo (funciona de qualquer pasta)
PASTA_DO_PROJETO = os.path.dirname(os.path.abspath(__file__))
CAMINHO_REGRAS = os.path.join(PASTA_DO_PROJETO, "base", "regras.json")


# valores aceitos em cada pergunta
OPCOES = {
    "modalidade": ["corrida", "futebol"],
    "pisada": ["neutra", "pronada", "supinada", "nao_sei"],
    "terreno": ["asfalto", "trilha"],
    "objetivo": ["treino", "prova"],
    "campo": ["natural", "sintetico", "salao"],
    "posicao": ["goleiro", "defensor", "meia", "atacante"],
    "frequencia": ["1", "2_ou_mais"],
    "pe_largo": ["sim", "nao"],
    "orcamento": ["baixo", "medio", "alto"],
}

# perguntas que precisam ser respondidas em cada modalidade
PERGUNTAS_CORRIDA = ["km_semana", "pisada", "peso", "terreno", "objetivo"]
PERGUNTAS_FUTEBOL = ["campo", "posicao", "frequencia"]
PERGUNTAS_GERAIS = ["pe_largo", "orcamento"]

# limites pra barrar número absurdo
KM_MAXIMO = 250
PESO_MINIMO = 30
PESO_MAXIMO = 200


def eh_numero(valor):
    # bool também é int no python, por isso a checagem extra
    return type(valor) in (int, float) and type(valor) != bool


def validar_entradas(respostas):
    erros = []

    modalidade = respostas.get("modalidade")
    if modalidade not in OPCOES["modalidade"]:
        erros.append("Escolha a modalidade: corrida ou futebol.")
        return erros

    if modalidade == "corrida":
        obrigatorias = PERGUNTAS_CORRIDA + PERGUNTAS_GERAIS
    else:
        obrigatorias = PERGUNTAS_FUTEBOL + PERGUNTAS_GERAIS

    for pergunta in obrigatorias:
        valor = respostas.get(pergunta)
        if valor is None or valor == "":
            erros.append("A pergunta '" + pergunta + "' não foi respondida.")
        elif pergunta in OPCOES and valor not in OPCOES[pergunta]:
            erros.append("Valor inválido em '" + pergunta + "': " + str(valor))

    if modalidade == "corrida":
        km = respostas.get("km_semana")
        peso = respostas.get("peso")

        if km is not None and km != "":
            if not eh_numero(km):
                erros.append("Quilômetros por semana precisa ser um número.")
            elif km < 0 or km > KM_MAXIMO:
                erros.append("Quilômetros por semana deve estar entre 0 e " + str(KM_MAXIMO) + ".")

        if peso is not None and peso != "":
            if not eh_numero(peso):
                erros.append("Peso precisa ser um número.")
            elif peso < PESO_MINIMO or peso > PESO_MAXIMO:
                erros.append("Peso deve estar entre " + str(PESO_MINIMO) + " e " + str(PESO_MAXIMO) + " kg.")

    return erros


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


def regra_pode_disparar(regra, fatos):
    # a regra só dispara se TODAS as condições forem verdadeiras
    for condicao in regra["se"]:
        if not avaliar_condicao(condicao, fatos):
            return False
    return True


def menor_certeza_das_condicoes(regra, certezas):
    menor = 1.0
    for condicao in regra["se"]:
        certeza_do_fato = certezas[condicao["fato"]]
        if certeza_do_fato < menor:
            menor = certeza_do_fato
    return menor


def encadeamento_para_frente(fatos_do_cliente, regras):
    fatos = dict(fatos_do_cliente)  # copia pra não mexer no original
    trilha = []

    # o que o cliente respondeu tem certeza total (100%)
    certezas = {}
    for nome in fatos:
        certezas[nome] = 1.0

    achou_fato_novo = True
    while achou_fato_novo:
        achou_fato_novo = False

        for regra in regras:
            nome = list(regra["entao"])[0]
            valor = regra["entao"][nome]

            # se esse fato já foi concluído, pula (não sobrescreve)
            if nome in fatos:
                continue

            if regra_pode_disparar(regra, fatos):
                # certeza do fato novo = o elo mais fraco entre a regra e os fatos que ela usou
                certeza = min(regra["certeza"], menor_certeza_das_condicoes(regra, certezas))

                fatos[nome] = valor
                certezas[nome] = certeza
                trilha.append({
                    "regra": regra["id"],
                    "descricao": regra["descricao"],
                    "condicoes": regra["se"],
                    "fato": nome,
                    "valor": valor,
                    "certeza": certeza,
                })
                achou_fato_novo = True

    return fatos, certezas, trilha


# ---------------- módulo de explicação ----------------

def texto_do_valor(valor):
    # lista vira "neutra ou supinada"
    if type(valor) == list:
        return " ou ".join(str(v) for v in valor)
    return str(valor)


def texto_da_condicao(condicao, fatos):
    fato = condicao["fato"]
    op = condicao["op"]
    if op == "==" or op == "in":
        op = "="
    elif op == "!=":
        op = "diferente de"

    texto = fato + " " + op + " " + texto_do_valor(condicao["valor"])

    # quando não é igualdade simples, mostra o valor que estava na memória
    if condicao["op"] != "==":
        texto += " (valor: " + str(fatos[fato]) + ")"
    return texto


def porcentagem(certeza):
    return str(round(certeza * 100)) + "%"


def gerar_explicacao(fatos_do_cliente, fatos, trilha):
    explicacao = []
    quem_concluiu = {}  # fato -> id da regra que concluiu ele

    for passo in trilha:
        partes = []
        for condicao in passo["condicoes"]:
            fato = condicao["fato"]
            if fato in fatos_do_cliente:
                origem = "informado pelo cliente"
            else:
                origem = "concluído pela regra " + quem_concluiu[fato]
            partes.append(texto_da_condicao(condicao, fatos) + " [" + origem + "]")

        texto = ("SE " + " E ".join(partes) +
                 " ENTÃO " + passo["fato"] + " = " + str(passo["valor"]))

        explicacao.append({
            "regra": passo["regra"],
            "texto": texto,
            "motivo": passo["descricao"],
            "certeza": porcentagem(passo["certeza"]),
        })
        quem_concluiu[passo["fato"]] = passo["regra"]

    return explicacao


# ---------------- consulta completa ----------------

MENSAGEM_SEM_CONCLUSAO = "Não foi possível concluir com as informações fornecidas."


def consultar(fatos_do_cliente, regras=None):
    if regras is None:
        regras = carregar_regras()

    fatos, certezas, trilha = encadeamento_para_frente(fatos_do_cliente, regras)

    resultado = {
        "concluiu": "recomendacao" in fatos,
        "recomendacao": fatos.get("recomendacao"),
        "linha_preco": fatos.get("linha_preco"),
        "observacao": fatos.get("observacao"),
        "certeza": certezas.get("recomendacao", 0),
        "fatos": fatos,
        "explicacao": gerar_explicacao(fatos_do_cliente, fatos, trilha),
    }
    if not resultado["concluiu"]:
        resultado["mensagem"] = MENSAGEM_SEM_CONCLUSAO
    return resultado


def mostrar_no_terminal(resultado):
    if resultado["concluiu"]:
        print("Recomendação:", resultado["recomendacao"])
        print("Linha de preço:", resultado["linha_preco"])
        if resultado["observacao"]:
            print("Observação:", resultado["observacao"])
        print("Certeza:", porcentagem(resultado["certeza"]))
    else:
        print(resultado["mensagem"])

    print("\nComo cheguei nisso:")
    if len(resultado["explicacao"]) == 0:
        print("  nenhuma regra foi disparada")
    for passo in resultado["explicacao"]:
        print(" ", passo["regra"], "-", passo["texto"], "(certeza " + passo["certeza"] + ")")
        print("     Por quê:", passo["motivo"])


# teste rápido: python motor.py
if __name__ == "__main__":
    clientes = [
        {"modalidade": "corrida", "km_semana": 10, "pisada": "nao_sei", "peso": 70,
         "terreno": "asfalto", "objetivo": "prova", "pe_largo": "nao", "orcamento": "baixo"},
        {"modalidade": "futebol", "campo": "sintetico", "posicao": "meia",
         "frequencia": "2_ou_mais", "pe_largo": "sim", "orcamento": "medio"},
        {"modalidade": "corrida", "km_semana": 40, "pisada": "neutra", "peso": 70,
         "terreno": "asfalto", "objetivo": "prova", "pe_largo": "nao", "orcamento": "baixo"},
    ]
    regras = carregar_regras()
    for numero, cliente in enumerate(clientes, start=1):
        print("=" * 60)
        print("Cliente", numero, ":", cliente)
        print("-" * 60)
        mostrar_no_terminal(consultar(cliente, regras))
        print()
