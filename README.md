# Passada Certa Esportes — Sistema Especialista de Recomendação de Calçados

Trabalho da disciplina **Programação de Sistemas Especialistas** — Ciência da Computação, Universidade Veiga de Almeida.
Aluno: **Leonan Pinheiro Costa**

**App online (sem instalar nada):** https://passada-certa.streamlit.app/

## 1. Contexto de negócio

A **Passada Certa Esportes** é uma loja (fictícia) de artigos esportivos focada em corrida e futebol.

**Problema:** vendedores recém-contratados não conhecem bem os tipos de calçado e acabam indicando o modelo
errado (ex.: tênis neutro para quem tem pisada pronada, chuteira de campo para quem joga society).
Isso gera **trocas, devoluções e clientes insatisfeitos**.

**Solução:** um sistema especialista que guarda o conhecimento do vendedor mais experiente da loja em
forma de regras SE/ENTÃO. O vendedor novo responde algumas perguntas sobre o cliente e o sistema
recomenda a categoria de calçado e a linha de preço, **explicando o porquê** de cada conclusão.

## 2. Como rodar

Precisa de **Python 3.11 ou mais novo** (exigência do Streamlit 1.67). Testado com Python 3.14 no Windows.

```bash
git clone https://github.com/LeonanPinheiro/passada-certa-sistema-especialista.git
cd passada-certa-sistema-especialista
pip install -r requirements.txt
python -m streamlit run app.py
```

O navegador abre em `http://localhost:8501`.

Outras formas de testar:

```bash
python motor.py          # teste rápido no terminal com 3 clientes de exemplo
python -m pytest -v      # testes automatizados
```

Se der problema:
- `streamlit não é reconhecido como comando`: use `python -m streamlit run app.py` (como acima).
- Erro ao instalar o Streamlit: confira a versão com `python --version` (precisa ser 3.11+).
- Para não misturar com outras bibliotecas, dá para usar um ambiente virtual:
  `python -m venv .venv`, depois `.venv\Scripts\activate` (Windows) ou `source .venv/bin/activate` (Linux/Mac).

## 3. Estrutura do projeto

```
├── app.py               # interface web (Streamlit)
├── motor.py             # motor de inferência: validação, encadeamento para frente, certeza e explicação
├── base/
│   ├── regras.json      # base de conhecimento (36 regras)
│   └── historico.csv    # atendimentos fictícios para as estatísticas
├── tests/test_motor.py  # testes automatizados (pytest)
├── pytest.ini
└── requirements.txt
```

## 4. Como o sistema funciona

### 4.1 Base de conhecimento
As regras ficam no arquivo externo `base/regras.json`. A loja pode alterar ou criar regras **sem mexer no
código**. Cada regra tem este formato:

```json
{
  "id": "R01", "camada": 1,
  "descricao": "Quem corre mais de 30 km por semana é corredor de volume e precisa de durabilidade.",
  "se": [
    {"fato": "modalidade", "op": "==", "valor": "corrida"},
    {"fato": "km_semana", "op": ">", "valor": 30}
  ],
  "entao": {"perfil": "corredor_volume"},
  "certeza": 0.9
}
```

- `se`: lista de condições (todas precisam ser verdadeiras — E lógico)
- `entao`: o fato que a regra conclui
- `certeza`: o quanto o especialista confia na regra (0 a 1)
- `descricao`: justificativa do especialista, usada no módulo de explicação
- Operadores aceitos: `==`, `!=`, `>`, `>=`, `<`, `<=`, `in`

### 4.2 Motor de inferência (encadeamento para frente)
O motor (`encadeamento_para_frente` em `motor.py`) começa com as respostas do cliente na **memória de
trabalho** e repete o ciclo:

1. percorre todas as regras;
2. se todas as condições de uma regra são verdadeiras e o fato dela ainda não é conhecido, a regra **dispara**
   e o fato novo entra na memória;
3. registra o disparo na **trilha** do raciocínio;
4. para quando uma passada inteira não gera nenhum fato novo.

As regras estão organizadas em 5 camadas encadeadas:

```
respostas do cliente → perfil / suporte → uso → categoria → linha de preço → recomendação
```

### 4.3 Fator de certeza
As respostas do cliente têm certeza 1.0. A certeza de um fato concluído é:

```
certeza = mínimo(certeza da regra, certezas dos fatos usados nas condições)
```

Usamos o **mínimo** ("a corrente é tão forte quanto o elo mais fraco"), como no MYCIN para condições
ligadas por E. O produto foi descartado porque diminuiria a certeza só por a cadeia ser longa, mesmo
sem nenhuma informação duvidosa. Assim, a certeza só cai quando entra uma regra fraca, por exemplo a
R07 (cliente não sabe a pisada, 60%).

### 4.4 Módulo de explicação ("como / por quê")
Para cada regra disparada o sistema mostra:
- as condições, indicando se cada fato foi **informado pelo cliente** ou **concluído pela regra X**;
- o fato concluído e a certeza;
- a justificativa do especialista (`descricao`).

Mesmo quando não chega a uma recomendação, o sistema mostra até onde o raciocínio foi.

### 4.5 Tratamento de exceções
- **Sem conclusão:** se nenhuma regra final dispara, aparece "Não foi possível concluir com as informações
  fornecidas." Exemplo: corredor de volume que quer tênis de competição com orçamento baixo (a loja não
  tem tênis de competição na linha econômica).
- **Entradas inválidas** (`validar_entradas`): pergunta sem resposta, valor fora das opções, km fora de
  0–250, peso fora de 30–200 kg, texto no lugar de número.
- **Base de conhecimento com erro:** se o JSON não puder ser lido, a interface mostra o erro e para.

### 4.6 Histórico e estatísticas
A aba **Histórico** lê `base/historico.csv` (50 atendimentos fictícios) e mostra a taxa de trocas antes
e depois do sistema e as recomendações mais frequentes.

## 5. Dicionário de fatos

### Fatos de entrada (respostas do cliente)
| Fato | Valores | Quando é perguntado |
|------|---------|---------------------|
| modalidade | corrida / futebol | sempre |
| km_semana | número (0 a 250) | corrida |
| pisada | neutra / pronada / supinada / nao_sei | corrida |
| peso | número em kg (30 a 200) | corrida |
| terreno | asfalto / trilha | corrida |
| objetivo | treino / prova | corrida |
| campo | natural / sintetico / salao | futebol |
| posicao | goleiro / defensor / meia / atacante | futebol |
| frequencia | 1 / 2_ou_mais (vezes por semana) | futebol |
| pe_largo | sim / nao | sempre |
| orcamento | baixo / medio / alto | sempre |

### Fatos concluídos pelo sistema
| Fato | Valores | Camada |
|------|---------|--------|
| perfil | corredor_iniciante / corredor_intermediario / corredor_volume / jogador_casual / jogador_assiduo | 1 |
| suporte | neutro / estabilidade | 1 |
| uso | treino_diario / competicao | 2 |
| categoria | tenis_trail / tenis_performance / tenis_estabilidade / tenis_amortecido / tenis_neutro_versatil / chuteira_campo_leve / chuteira_campo_resistente / chuteira_society / tenis_futsal | 3 |
| observacao | forma_larga | 3 |
| linha_preco | economica (até R$ 300) / intermediaria (R$ 300–600) / premium (acima de R$ 600) | 4 |
| recomendacao | texto com o calçado recomendado | 5 |

## 6. Dicionário de regras

| ID | Camada | SE | ENTÃO | Certeza | Justificativa |
|----|--------|----|-------|---------|---------------|
| R01 | 1 | modalidade == corrida E km_semana > 30 | perfil = corredor_volume | 0.9 | Quem corre mais de 30 km por semana é corredor de volume e precisa de durabilidade. |
| R02 | 1 | modalidade == corrida E km_semana >= 15 E km_semana <= 30 | perfil = corredor_intermediario | 0.85 | Entre 15 e 30 km por semana o corredor já tem rotina, mas ainda não é de alto volume. |
| R03 | 1 | modalidade == corrida E km_semana < 15 | perfil = corredor_iniciante | 0.9 | Menos de 15 km por semana indica corredor iniciante. |
| R04 | 1 | modalidade == corrida E pisada == pronada | suporte = estabilidade | 0.9 | Pisada pronada (pé gira para dentro) pede tênis com suporte de estabilidade. |
| R05 | 1 | modalidade == corrida E pisada in neutra ou supinada | suporte = neutro | 0.85 | Pisada neutra ou supinada se adapta bem a tênis neutro, sem apoio medial. |
| R06 | 1 | modalidade == corrida E pisada == nao_sei E peso >= 85 | suporte = estabilidade | 0.6 | Cliente não sabe a pisada e pesa 85 kg ou mais: por segurança, indicar estabilidade (palpite do vendedor). |
| R07 | 1 | modalidade == corrida E pisada == nao_sei E peso < 85 | suporte = neutro | 0.6 | Cliente não sabe a pisada e pesa menos de 85 kg: o mais provável é que um tênis neutro sirva (palpite do vendedor). |
| R08 | 2 | objetivo == treino | uso = treino_diario | 0.95 | Quem compra para treinar precisa de um tênis para o uso do dia a dia. |
| R09 | 2 | objetivo == prova E perfil in corredor_intermediario ou corredor_volume | uso = competicao | 0.85 | Corredor intermediário ou de volume que vai fazer prova pode usar um tênis de competição. |
| R10 | 2 | objetivo == prova E perfil == corredor_iniciante | uso = treino_diario | 0.8 | Iniciante deve correr a prova com o mesmo tipo de tênis em que treina, para evitar lesões. |
| R11 | 3 | modalidade == corrida E terreno == trilha | categoria = tenis_trail | 0.95 | Corrida em trilha exige solado com cravos e proteção, independente do perfil. |
| R12 | 3 | terreno == asfalto E uso == competicao | categoria = tenis_performance | 0.85 | No asfalto, para competição, o indicado é um tênis leve de performance. |
| R13 | 3 | terreno == asfalto E uso == treino_diario E suporte == estabilidade | categoria = tenis_estabilidade | 0.9 | Treino no asfalto com necessidade de suporte: tênis de estabilidade. |
| R14 | 3 | terreno == asfalto E uso == treino_diario E suporte == neutro E perfil == corredor_volume | categoria = tenis_amortecido | 0.85 | Corredor de volume com pisada neutra precisa de muito amortecimento para aguentar a quilometragem. |
| R15 | 3 | terreno == asfalto E uso == treino_diario E suporte == neutro E perfil in corredor_iniciante ou corredor_intermediario | categoria = tenis_neutro_versatil | 0.85 | Iniciante ou intermediário com pisada neutra fica bem com um tênis neutro versátil. |
| R16 | 1 | modalidade == futebol E frequencia == 2_ou_mais | perfil = jogador_assiduo | 0.9 | Quem joga 2 ou mais vezes por semana desgasta mais o calçado: jogador assíduo. |
| R17 | 1 | modalidade == futebol E frequencia == 1 | perfil = jogador_casual | 0.9 | Quem joga 1 vez por semana é jogador casual. |
| R18 | 3 | modalidade == futebol E campo == natural E posicao == atacante | categoria = chuteira_campo_leve | 0.85 | Atacante em campo de grama natural precisa de chuteira leve para ganhar velocidade. |
| R19 | 3 | modalidade == futebol E campo == natural E posicao in goleiro ou defensor ou meia | categoria = chuteira_campo_resistente | 0.85 | Goleiro, defensor e meia em grama natural precisam de chuteira mais resistente e firme. |
| R20 | 3 | modalidade == futebol E campo == sintetico | categoria = chuteira_society | 0.95 | Grama sintética pede chuteira society, com solado de borracha e travas baixas. |
| R21 | 3 | modalidade == futebol E campo == salao | categoria = tenis_futsal | 0.95 | Quadra de salão pede tênis de futsal com sola lisa, que não escorrega nem risca o piso. |
| R22 | 3 | pe_largo == sim | observacao = forma_larga | 0.9 | Cliente com pé largo deve experimentar modelos de forma larga para evitar bolhas e dor. |
| R23 | 4 | orcamento == alto | linha_preco = premium | 0.95 | Orçamento alto: oferecer a linha premium (acima de R$ 600). |
| R24 | 4 | orcamento == medio | linha_preco = intermediaria | 0.95 | Orçamento médio: oferecer a linha intermediária (R$ 300 a R$ 600). |
| R25 | 4 | orcamento == baixo E categoria in tenis_trail ou tenis_estabilidade ou tenis_amortecido ou tenis_neutro_versatil | linha_preco = economica | 0.85 | Orçamento baixo na corrida: existe linha econômica (até R$ 300) para todas as categorias, exceto tênis de competição. |
| R26 | 4 | orcamento == baixo E perfil == jogador_casual | linha_preco = economica | 0.85 | Jogador casual com orçamento baixo: a linha econômica atende bem. |
| R27 | 4 | orcamento == baixo E perfil == jogador_assiduo | linha_preco = economica | 0.6 | Jogador assíduo com orçamento baixo: linha econômica, mas pode durar pouco com o uso frequente. |
| R28 | 5 | categoria == tenis_trail E linha_preco in economica ou intermediaria ou premium | recomendacao = Tênis de trilha com cravos e proteção na biqueira | 0.95 | Categoria trail com linha de preço definida: recomendar tênis de trilha. |
| R29 | 5 | categoria == tenis_performance E linha_preco in economica ou intermediaria ou premium | recomendacao = Tênis leve de competição com entressola responsiva | 0.85 | Categoria performance com linha de preço definida: recomendar tênis de competição. |
| R30 | 5 | categoria == tenis_estabilidade E linha_preco in economica ou intermediaria ou premium | recomendacao = Tênis de estabilidade com apoio no arco medial | 0.9 | Categoria estabilidade com linha de preço definida: recomendar tênis de estabilidade. |
| R31 | 5 | categoria == tenis_amortecido E linha_preco in economica ou intermediaria ou premium | recomendacao = Tênis de amortecimento máximo para alta quilometragem | 0.9 | Categoria amortecido com linha de preço definida: recomendar tênis de amortecimento máximo. |
| R32 | 5 | categoria == tenis_neutro_versatil E linha_preco in economica ou intermediaria ou premium | recomendacao = Tênis neutro versátil para treinos do dia a dia | 0.9 | Categoria neutro versátil com linha de preço definida: recomendar tênis neutro de treino. |
| R33 | 5 | categoria == chuteira_campo_leve E linha_preco in economica ou intermediaria ou premium | recomendacao = Chuteira de campo leve com travas para velocidade | 0.85 | Categoria chuteira de campo leve com linha de preço definida: recomendar chuteira de velocidade. |
| R34 | 5 | categoria == chuteira_campo_resistente E linha_preco in economica ou intermediaria ou premium | recomendacao = Chuteira de campo com cabedal reforçado e travas FG | 0.85 | Categoria chuteira de campo resistente com linha de preço definida: recomendar chuteira reforçada. |
| R35 | 5 | categoria == chuteira_society E linha_preco in economica ou intermediaria ou premium | recomendacao = Chuteira society com solado de borracha (TF) | 0.95 | Categoria society com linha de preço definida: recomendar chuteira society. |
| R36 | 5 | categoria == tenis_futsal E linha_preco in economica ou intermediaria ou premium | recomendacao = Tênis de futsal com sola lisa de borracha (IC) | 0.95 | Categoria futsal com linha de preço definida: recomendar tênis de futsal. |

## 7. Testes automatizados

`tests/test_motor.py` tem 16 testes com pytest cobrindo: operadores, cenários de corrida e futebol,
fator de certeza, caso sem conclusão, módulo de explicação e entradas inválidas.

```bash
python -m pytest -v
```
