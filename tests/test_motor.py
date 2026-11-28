import motor

regras = motor.carregar_regras()


# clientes base pra não repetir o dicionário inteiro em todo teste
def cliente_corrida(**mudancas):
    cliente = {"modalidade": "corrida", "km_semana": 20, "pisada": "neutra", "peso": 70,
               "terreno": "asfalto", "objetivo": "treino", "pe_largo": "nao", "orcamento": "medio"}
    cliente.update(mudancas)
    return cliente


def cliente_futebol(**mudancas):
    cliente = {"modalidade": "futebol", "campo": "sintetico", "posicao": "meia",
               "frequencia": "1", "pe_largo": "nao", "orcamento": "medio"}
    cliente.update(mudancas)
    return cliente


def regras_disparadas(resultado):
    return [passo["regra"] for passo in resultado["explicacao"]]


# ---------------- base de conhecimento e operadores ----------------

def test_base_tem_pelo_menos_20_regras():
    assert len(regras) >= 20


def test_operadores():
    fatos = {"km_semana": 40, "pisada": "neutra"}
    assert motor.avaliar_condicao({"fato": "km_semana", "op": ">", "valor": 30}, fatos)
    assert motor.avaliar_condicao({"fato": "km_semana", "op": "<=", "valor": 40}, fatos)
    assert motor.avaliar_condicao({"fato": "pisada", "op": "in", "valor": ["neutra", "supinada"]}, fatos)
    assert motor.avaliar_condicao({"fato": "pisada", "op": "!=", "valor": "pronada"}, fatos)
    # fato que não existe e comparação de texto com número dão falso
    assert not motor.avaliar_condicao({"fato": "peso", "op": ">", "valor": 80}, fatos)
    assert not motor.avaliar_condicao({"fato": "pisada", "op": ">", "valor": 30}, fatos)


# ---------------- cenários de corrida ----------------

def test_iniciante_que_nao_sabe_a_pisada():
    resultado = motor.consultar(cliente_corrida(km_semana=10, pisada="nao_sei", objetivo="prova",
                                                orcamento="baixo"), regras)
    assert resultado["recomendacao"] == "Tênis neutro versátil para treinos do dia a dia"
    assert resultado["linha_preco"] == "economica"
    assert resultado["certeza"] == 0.6  # caiu por causa do palpite da R07
    assert regras_disparadas(resultado) == ["R03", "R07", "R10", "R15", "R25", "R32"]


def test_corredor_de_volume_neutro_recebe_amortecido():
    resultado = motor.consultar(cliente_corrida(km_semana=50, orcamento="alto"), regras)
    assert resultado["recomendacao"] == "Tênis de amortecimento máximo para alta quilometragem"
    assert resultado["linha_preco"] == "premium"


def test_pisada_pronada_recebe_estabilidade():
    resultado = motor.consultar(cliente_corrida(pisada="pronada"), regras)
    assert resultado["recomendacao"] == "Tênis de estabilidade com apoio no arco medial"
    assert "R04" in regras_disparadas(resultado)


def test_trilha_independe_do_perfil():
    resultado = motor.consultar(cliente_corrida(terreno="trilha", pisada="pronada"), regras)
    assert resultado["recomendacao"] == "Tênis de trilha com cravos e proteção na biqueira"


# ---------------- cenários de futebol ----------------

def test_futebol_society_com_pe_largo():
    resultado = motor.consultar(cliente_futebol(pe_largo="sim", frequencia="2_ou_mais"), regras)
    assert resultado["recomendacao"] == "Chuteira society com solado de borracha (TF)"
    assert resultado["observacao"] == "forma_larga"


def test_atacante_em_campo_natural():
    resultado = motor.consultar(cliente_futebol(campo="natural", posicao="atacante"), regras)
    assert resultado["recomendacao"] == "Chuteira de campo leve com travas para velocidade"


def test_jogador_assiduo_com_orcamento_baixo_tem_certeza_menor():
    resultado = motor.consultar(cliente_futebol(campo="salao", frequencia="2_ou_mais",
                                                orcamento="baixo"), regras)
    assert resultado["recomendacao"] == "Tênis de futsal com sola lisa de borracha (IC)"
    assert resultado["certeza"] == 0.6  # R27


# ---------------- sem conclusão ----------------

def test_competicao_com_orcamento_baixo_nao_conclui():
    resultado = motor.consultar(cliente_corrida(km_semana=40, objetivo="prova", orcamento="baixo"), regras)
    assert resultado["concluiu"] is False
    assert resultado["recomendacao"] is None
    assert resultado["mensagem"] == motor.MENSAGEM_SEM_CONCLUSAO
    # mesmo sem concluir, mostra até onde chegou
    assert regras_disparadas(resultado)[-1] == "R12"


# ---------------- módulo de explicação ----------------

def test_explicacao_mostra_de_onde_veio_cada_fato():
    resultado = motor.consultar(cliente_corrida(km_semana=10), regras)
    primeiro = resultado["explicacao"][0]
    assert primeiro["regra"] == "R03"
    assert "informado pelo cliente" in primeiro["texto"]

    textos = " ".join(passo["texto"] for passo in resultado["explicacao"])
    assert "concluído pela regra R03" in textos


# ---------------- entradas inválidas ----------------

def test_entrada_valida_nao_tem_erro():
    assert motor.validar_entradas(cliente_corrida()) == []
    assert motor.validar_entradas(cliente_futebol()) == []


def test_sem_modalidade():
    erros = motor.validar_entradas({})
    assert len(erros) == 1


def test_pergunta_sem_resposta():
    erros = motor.validar_entradas(cliente_futebol(posicao=None))
    assert len(erros) == 1
    assert "posicao" in erros[0]


def test_numeros_negativos_ou_absurdos():
    assert len(motor.validar_entradas(cliente_corrida(km_semana=-5))) == 1
    assert len(motor.validar_entradas(cliente_corrida(peso=500))) == 1
    assert len(motor.validar_entradas(cliente_corrida(peso="abc"))) == 1


def test_valor_fora_das_opcoes():
    erros = motor.validar_entradas(cliente_corrida(pisada="torta"))
    assert len(erros) == 1
