import csv
import os

import streamlit as st

import motor

CAMINHO_HISTORICO = os.path.join(motor.PASTA_DO_PROJETO, "base", "historico.csv")

# texto bonito pra mostrar na tela no lugar dos códigos internos
ROTULOS = {
    "corrida": "Corrida", "futebol": "Futebol",
    "neutra": "Neutra", "pronada": "Pronada (pé gira para dentro)",
    "supinada": "Supinada (pé gira para fora)", "nao_sei": "Não sei",
    "asfalto": "Asfalto / rua", "trilha": "Trilha / terra",
    "treino": "Treinos do dia a dia", "prova": "Uma prova / competição",
    "natural": "Grama natural (campo)", "sintetico": "Grama sintética (society)",
    "salao": "Quadra (futsal)",
    "goleiro": "Goleiro", "defensor": "Defensor", "meia": "Meia", "atacante": "Atacante",
    "1": "1 vez por semana", "2_ou_mais": "2 ou mais vezes por semana",
    "sim": "Sim", "nao": "Não",
    "baixo": "Baixo (até R$ 300)", "medio": "Médio (R$ 300 a R$ 600)", "alto": "Alto (acima de R$ 600)",
}

NOMES_LINHA = {
    "economica": "Econômica (até R$ 300)",
    "intermediaria": "Intermediária (R$ 300 a R$ 600)",
    "premium": "Premium (acima de R$ 600)",
}

NOMES_OBSERVACAO = {
    "forma_larga": "Cliente tem pé largo: mostrar modelos de forma larga.",
}


def rotulo(valor):
    return ROTULOS.get(valor, valor)


def pergunta_de_escolha(texto, fato):
    return st.selectbox(texto, motor.OPCOES[fato], index=None,
                        placeholder="Selecione...", format_func=rotulo)


def ler_historico():
    with open(CAMINHO_HISTORICO, encoding="utf-8") as arquivo:
        return list(csv.DictReader(arquivo))


def taxa_de_troca(atendimentos):
    if len(atendimentos) == 0:
        return 0
    trocas = 0
    for atendimento in atendimentos:
        if atendimento["houve_troca"] == "sim":
            trocas += 1
    return trocas / len(atendimentos) * 100


# ---------------- cabeçalho ----------------

st.set_page_config(page_title="Passada Certa Esportes", page_icon="👟")

st.title("👟 Passada Certa Esportes")
st.caption("Sistema especialista de recomendação de calçados esportivos")
st.markdown(
    "**O problema:** vendedores novos indicam o calçado errado e isso gera trocas, "
    "devoluções e clientes insatisfeitos. Este sistema guarda o conhecimento do "
    "vendedor mais experiente da loja em forma de regras e ajuda no atendimento."
)

# se o JSON estiver quebrado, avisa e para em vez de dar erro feio
try:
    regras = motor.carregar_regras()
except Exception as erro:
    st.error("Não consegui carregar a base de conhecimento (base/regras.json): " + str(erro))
    st.stop()

aba_atendimento, aba_historico, aba_regras = st.tabs(
    ["Atendimento", "Histórico", "Base de conhecimento"])


# ---------------- aba de atendimento ----------------

with aba_atendimento:
    st.subheader("Perguntas ao cliente")

    respostas = {}
    respostas["modalidade"] = st.radio("Qual esporte o cliente pratica?", motor.OPCOES["modalidade"],
                                       index=None, format_func=rotulo, horizontal=True)

    if respostas["modalidade"] == "corrida":
        respostas["km_semana"] = st.number_input("Quantos km corre por semana?", value=None, step=1,
                                                 placeholder="ex.: 20")
        respostas["pisada"] = pergunta_de_escolha("Tipo de pisada", "pisada")
        respostas["peso"] = st.number_input("Peso (kg)", value=None, step=1, placeholder="ex.: 75")
        respostas["terreno"] = pergunta_de_escolha("Onde costuma correr?", "terreno")
        respostas["objetivo"] = pergunta_de_escolha("Para que vai usar o tênis?", "objetivo")

    elif respostas["modalidade"] == "futebol":
        respostas["campo"] = pergunta_de_escolha("Em que tipo de campo joga?", "campo")
        respostas["posicao"] = pergunta_de_escolha("Posição", "posicao")
        respostas["frequencia"] = pergunta_de_escolha("Quantas vezes joga por semana?", "frequencia")

    if respostas["modalidade"] is not None:
        respostas["pe_largo"] = pergunta_de_escolha("O cliente tem pé largo?", "pe_largo")
        respostas["orcamento"] = pergunta_de_escolha("Orçamento", "orcamento")

    if st.button("Recomendar calçado", type="primary"):
        erros = motor.validar_entradas(respostas)

        if len(erros) > 0:
            st.error("Corrija as respostas antes de continuar:")
            for erro in erros:
                st.write("- " + erro)
        else:
            resultado = motor.consultar(respostas, regras)

            st.subheader("Resultado")
            if resultado["concluiu"]:
                st.success("**Recomendação:** " + resultado["recomendacao"])

                coluna1, coluna2 = st.columns(2)
                coluna1.metric("Linha de preço", NOMES_LINHA[resultado["linha_preco"]])
                coluna2.metric("Certeza", motor.porcentagem(resultado["certeza"]))
                st.progress(resultado["certeza"])

                if resultado["certeza"] < 0.7:
                    st.warning("Certeza baixa: vale confirmar com o cliente antes de fechar "
                               "(ex.: fazer o teste de pisada na loja).")
                if resultado["observacao"]:
                    st.info(NOMES_OBSERVACAO.get(resultado["observacao"], resultado["observacao"]))
            else:
                st.warning(resultado["mensagem"])
                st.write("O raciocínio chegou até o ponto abaixo, mas nenhuma regra "
                         "conseguiu fechar uma recomendação.")

            # módulo de explicação
            st.subheader("Por quê? (como o sistema chegou nisso)")
            if len(resultado["explicacao"]) == 0:
                st.write("Nenhuma regra foi disparada com essas respostas.")
            for passo in resultado["explicacao"]:
                st.markdown("**" + passo["regra"] + "** (certeza " + passo["certeza"] + ")  \n"
                            + passo["texto"] + "  \n*Por quê:* " + passo["motivo"])

            with st.expander("Ver todos os fatos (memória de trabalho)"):
                st.write("**Informados pelo cliente:**", respostas)
                concluidos = {}
                for nome in resultado["fatos"]:
                    if nome not in respostas:
                        concluidos[nome] = resultado["fatos"][nome]
                st.write("**Concluídos pelo sistema:**", concluidos)


# ---------------- aba de histórico (dados fictícios) ----------------

with aba_historico:
    st.subheader("Histórico de atendimentos (dados fictícios)")

    try:
        historico = ler_historico()
    except Exception as erro:
        st.error("Não consegui ler o histórico: " + str(erro))
        historico = []

    if len(historico) > 0:
        antes = [a for a in historico if a["periodo"] == "antes"]
        depois = [a for a in historico if a["periodo"] == "depois"]

        coluna1, coluna2, coluna3 = st.columns(3)
        coluna1.metric("Atendimentos", len(historico))
        coluna2.metric("Trocas antes do sistema", str(round(taxa_de_troca(antes))) + "%")
        coluna3.metric("Trocas com o sistema", str(round(taxa_de_troca(depois))) + "%")

        # conta quantas vezes cada calçado foi recomendado
        contagem = {}
        for atendimento in historico:
            nome = atendimento["recomendacao"]
            contagem[nome] = contagem.get(nome, 0) + 1

        st.write("**Recomendações mais frequentes**")
        st.bar_chart({"calçado": list(contagem.keys()), "quantidade": list(contagem.values())},
                     x="calçado", y="quantidade", horizontal=True)

        st.write("**Todos os atendimentos**")
        st.dataframe(historico, width="stretch")


# ---------------- aba da base de conhecimento ----------------

with aba_regras:
    st.subheader("Regras carregadas de base/regras.json")
    st.write("Total de regras:", len(regras))

    tabela = []
    for regra in regras:
        condicoes = []
        for condicao in regra["se"]:
            condicoes.append(condicao["fato"] + " " + condicao["op"] + " " + motor.texto_do_valor(condicao["valor"]))
        nome = list(regra["entao"])[0]
        tabela.append({
            "ID": regra["id"],
            "Camada": regra["camada"],
            "SE": " E ".join(condicoes),
            "ENTÃO": nome + " = " + str(regra["entao"][nome]),
            "Certeza": regra["certeza"],
        })
    st.dataframe(tabela, width="stretch", hide_index=True)
