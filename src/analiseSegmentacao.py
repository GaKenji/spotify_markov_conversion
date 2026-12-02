from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


ARQUIVO_DADOS = Path(__file__).resolve().parent.parent / "data" / "Spotify_data.xlsx"

COL_PLANO = "spotify_subscription_plan"
COL_TEMPO = "spotify_usage_period"
COL_FREQUENCIA_PODCAST = "pod_lis_frequency"
COL_INTENCAO = "premium_sub_willingness"

PLANO_FREE = "Free (ad-supported)"
TEMPO_FREE_NOVATO = "Less than 6 months"

PERMANENCIA = 0.70
PROB_SAIDA = 1 - PERMANENCIA

#matriz de referência - ordem dos estados: free novato, premium, free Resistente

P_ATUAL = np.array(
    [
        [0.70, 0.03928571, 0.26071429],
        [0.00, 1.00000000, 0.00000000],
        [0.00, 0.00000000, 1.00000000],
    ],
    dtype=float,
)

#hipótese financeira
QUANTIDADE_PROJETADA = 10_000
PRECO_INDIVIDUAL = 119.00

ESTADOS = ["Free Novato", "Premium", "Free Resistente"]


def localizar_planilha() -> Path:
    if ARQUIVO_DADOS is not None:
        caminho = Path(ARQUIVO_DADOS).expanduser()
        if not caminho.is_absolute():
            caminho = Path(__file__).resolve().parent.parent / caminho
        caminho = caminho.resolve()
        if caminho.exists():
            return caminho
        raise FileNotFoundError(f"Planilha não encontrada em: {caminho}")

    pasta_script = Path(__file__).resolve().parent
    pasta_projeto = pasta_script.parent
    pastas = [
        pasta_projeto / "data",
        pasta_projeto,
        pasta_script,
        Path.cwd(),
    ]
    nomes = ["Spotify_data.xlsx", "Spotify_data(1).xlsx"]

    candidatos = [pasta / nome for pasta in pastas for nome in nomes]
    for caminho in candidatos:
        if caminho.exists():
            return caminho.resolve()

    raise FileNotFoundError(
        "Não encontrei a planilha. Coloque Spotify_data.xlsx ou "
        "Spotify_data(1).xlsx dentro de data/, na raiz do projeto ou ao "
        "lado deste script."
    )


def localizar_pasta_outputs() -> Path:
    pasta_projeto = Path(__file__).resolve().parent.parent
    pasta_saida = pasta_projeto / "outputs"
    pasta_saida.mkdir(parents=True, exist_ok=True)
    return pasta_saida


def calcular_cadeia(probabilidade_yes: float) -> dict:
    if not 0 <= probabilidade_yes <= 1:
        raise ValueError("A probabilidade de Yes deve estar entre 0 e 1.")

    probabilidade_no = 1 - probabilidade_yes
    P = np.array(
        [
            [
                PERMANENCIA,
                PROB_SAIDA * probabilidade_yes,
                PROB_SAIDA * probabilidade_no,
            ],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
        ],
        dtype=float,
    )

    Q = P[:1, :1]
    R = P[:1, 1:]
    N = np.linalg.inv(np.eye(Q.shape[0]) - Q)
    B = N @ R

    return {
        "P": P,
        "Q": Q,
        "R": R,
        "N": N,
        "B": B,
        "ciclos": float(N.sum()),
    }


def mostrar_matriz(nome: str, matriz: np.ndarray) -> None:
    print(f"\n{nome}:")
    print(np.array2string(matriz, precision=6, suppress_small=True))


def moeda(valor: float) -> str:
    texto = f"{valor:,.2f}"
    texto = texto.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"Rs {texto}"


def percentual(valor: float) -> str:
    return f"{valor * 100:.2f}%".replace(".", ",")


def salvar_figura(figura, caminho: Path) -> None:
    figura.savefig(caminho, dpi=220, bbox_inches="tight")
    plt.close(figura)
    print(f"Imagem salva: {caminho}")


def salvar_matriz_png(
    nome_arquivo: str,
    titulo: str,
    matriz: np.ndarray,
    nomes_linhas: list[str],
    nomes_colunas: list[str],
    pasta_saida: Path,
    formato_percentual: bool = False,
) -> None:
    
    if formato_percentual:
        celulas = [[f"{valor:.2%}" for valor in linha] for linha in matriz]
    else:
        celulas = [[f"{valor:.4f}" for valor in linha] for linha in matriz]

    altura = max(3.2, 1.1 + 0.75 * len(nomes_linhas))
    figura, eixo = plt.subplots(figsize=(9, altura))
    eixo.axis("off")
    eixo.set_title(titulo, fontsize=15, fontweight="bold", pad=18)
    tabela = eixo.table(
        cellText=celulas,
        rowLabels=nomes_linhas,
        colLabels=nomes_colunas,
        cellLoc="center",
        rowLoc="center",
        loc="center",
    )
    tabela.auto_set_font_size(False)
    tabela.set_fontsize(11)
    tabela.scale(1.15, 1.8)
    salvar_figura(figura, pasta_saida / nome_arquivo)


def salvar_tabela_png(
    nome_arquivo: str,
    titulo: str,
    cabecalhos: list[str],
    linhas: list[list[str]],
    pasta_saida: Path,
) -> None:
    largura = max(14, len(cabecalhos) * 2.2)
    altura = max(3.8, 2.0 + len(linhas) * 0.8)
    figura, eixo = plt.subplots(figsize=(largura, altura))
    eixo.axis("off")
    eixo.set_title(titulo, fontsize=15, fontweight="bold", pad=18)

    #larguras proporcionais p/ evitar que títulos e perfis longos se sobreponham
    larguras = None
    if len(cabecalhos) == 7:
        larguras = [0.22, 0.09, 0.07, 0.07, 0.15, 0.16, 0.24]

    tabela = eixo.table(
        cellText=linhas,
        colLabels=cabecalhos,
        cellLoc="center",
        colWidths=larguras,
        loc="center",
        bbox=[0.01, 0.08, 0.98, 0.66],
    )
    tabela.auto_set_font_size(False)
    tabela.set_fontsize(9)
    tabela.scale(1.0, 1.9)
    for celula in tabela.get_celld().values():
        celula.get_text().set_wrap(True)
    salvar_figura(figura, pasta_saida / nome_arquivo)


def gerar_visualizacoes(
    pasta_saida: Path,
    resultados_perfis: dict,
    P_atual: np.ndarray,
    P_otimizado: np.ndarray,
    N_atual: np.ndarray,
    B_atual: np.ndarray,
    B_otimizado: np.ndarray,
    tabela_perfis: pd.DataFrame,
    usuarios_premium_atual: float,
    usuarios_premium_otimizado: float,
    receita_atual: float,
    receita_otimizada: float,
) -> None:
    nomes_perfis = [
        "Ouvintes frequentes",
        "Ouvintes ocasionais/não ouvintes",
    ]
    frequentes = resultados_perfis[nomes_perfis[0]]
    ocasionais = resultados_perfis[nomes_perfis[1]]

    figura, eixo = plt.subplots(figsize=(9, 5.5))
    valores = [frequentes["participantes"], ocasionais["participantes"]]
    barras = eixo.bar(["Ouvintes frequentes", "Ouvintes ocasionais / não ouvintes"], valores)
    eixo.set_title("Segmentação dos 84 usuários Free Novatos", fontsize=15, fontweight="bold")
    eixo.set_ylabel("Quantidade de participantes")
    eixo.set_ylim(0, max(valores) * 1.2)
    eixo.grid(axis="y", alpha=0.25)
    for barra, valor in zip(barras, valores):
        eixo.text(barra.get_x() + barra.get_width() / 2, valor + 1, str(valor), ha="center", fontweight="bold")
    figura.tight_layout()
    salvar_figura(figura, pasta_saida / "01_segmentacao_participantes.png")

    figura, eixo = plt.subplots(figsize=(9, 5.5))
    valores_yes = [frequentes["percentual_yes"] * 100, ocasionais["percentual_yes"] * 100]
    rotulos = [
        f"Frequentes (n={frequentes['participantes']})",
        f"Ocasionais/não ouvintes (n={ocasionais['participantes']})",
    ]
    barras = eixo.barh(rotulos, valores_yes)
    eixo.set_title("Intenção declarada de assinar Premium", fontsize=15, fontweight="bold")
    eixo.set_xlabel("Respostas Yes (%)")
    eixo.set_xlim(0, max(valores_yes) * 1.35)
    eixo.xaxis.set_major_formatter(PercentFormatter(xmax=100))
    eixo.grid(axis="x", alpha=0.25)
    for barra, valor in zip(barras, valores_yes):
        eixo.text(valor + 0.3, barra.get_y() + barra.get_height() / 2, f"{valor:.2f}%".replace(".", ","), va="center", fontweight="bold")
    figura.tight_layout()
    salvar_figura(figura, pasta_saida / "02_intencao_premium_por_perfil.png")

    salvar_matriz_png(
        "03_matriz_P_ouvintes_frequentes.png",
        "Matriz de transição P — Ouvintes frequentes",
        frequentes["P"], ESTADOS, ESTADOS, pasta_saida, formato_percentual=True,
    )
    salvar_matriz_png(
        "04_matriz_P_ouvintes_ocasionais.png",
        "Matriz de transição P — Ouvintes ocasionais/não ouvintes",
        ocasionais["P"], ESTADOS, ESTADOS, pasta_saida, formato_percentual=True,
    )

    salvar_matriz_png(
        "05_matriz_P_cenario_atual.png",
        "Matriz de transição P — cenário atual",
        P_atual, ESTADOS, ESTADOS, pasta_saida, formato_percentual=True,
    )
    salvar_matriz_png(
        "06_matriz_P_cenario_otimizado.png",
        "Matriz de transição P — cenário otimizado",
        P_otimizado, ESTADOS, ESTADOS, pasta_saida, formato_percentual=True,
    )

    salvar_matriz_png(
        "07_matriz_fundamental_N.png",
        "Matriz fundamental N — ambos os perfis e cenários",
        N_atual,
        ["Free Novato"],
        ["Free Novato"],
        pasta_saida,
    )

    salvar_matriz_png(
        "08_probabilidades_absorcao_B_frequentes.png",
        "Probabilidades finais de absorção B — Ouvintes frequentes",
        frequentes["B"],
        ["Free Novato"],
        ["Premium", "Free Resistente"],
        pasta_saida,
        formato_percentual=True,
    )
    salvar_matriz_png(
        "09_probabilidades_absorcao_B_ocasionais.png",
        "Probabilidades finais de absorção B — Ouvintes ocasionais/não ouvintes",
        ocasionais["B"],
        ["Free Novato"],
        ["Premium", "Free Resistente"],
        pasta_saida,
        formato_percentual=True,
    )

    figura, eixo = plt.subplots(figsize=(9, 5.5))
    x = np.arange(2)
    largura = 0.34
    premium = [float(frequentes["B"][0, 0]) * 100, float(ocasionais["B"][0, 0]) * 100]
    resistente = [float(frequentes["B"][0, 1]) * 100, float(ocasionais["B"][0, 1]) * 100]
    barras1 = eixo.bar(x - largura / 2, premium, largura, label="Premium")
    barras2 = eixo.bar(x + largura / 2, resistente, largura, label="Free Resistente")
    eixo.set_title("Probabilidades finais de absorção por perfil", fontsize=15, fontweight="bold")
    eixo.set_ylabel("Probabilidade (%)")
    eixo.set_xticks(x, ["Ouvintes frequentes", "Ouvintes ocasionais"])
    eixo.set_ylim(0, 100)
    eixo.yaxis.set_major_formatter(PercentFormatter(xmax=100))
    eixo.grid(axis="y", alpha=0.25)
    eixo.legend()
    for grupo in (barras1, barras2):
        for barra in grupo:
            altura = barra.get_height()
            eixo.text(barra.get_x() + barra.get_width() / 2, altura + 1, f"{altura:.2f}%".replace(".", ","), ha="center", fontsize=9)
    figura.tight_layout()
    salvar_figura(figura, pasta_saida / "10_comparacao_absorcao_perfis.png")

    figura, eixo = plt.subplots(figsize=(9, 5.5))
    x = np.arange(2)
    largura = 0.34
    premium_cenarios = [float(B_atual[0, 0]) * 100, float(B_otimizado[0, 0]) * 100]
    resistente_cenarios = [float(B_atual[0, 1]) * 100, float(B_otimizado[0, 1]) * 100]
    barras1 = eixo.bar(x - largura / 2, premium_cenarios, largura, label="Absorção Premium")
    barras2 = eixo.bar(x + largura / 2, resistente_cenarios, largura, label="Absorção Free Resistente")
    eixo.set_title("Cenário atual versus cenário otimizado", fontsize=15, fontweight="bold")
    eixo.set_ylabel("Probabilidade final de absorção (%)")
    eixo.set_xticks(x, ["Atual", "Otimizado"])
    eixo.set_ylim(0, 100)
    eixo.yaxis.set_major_formatter(PercentFormatter(xmax=100))
    eixo.grid(axis="y", alpha=0.25)
    eixo.legend()
    for grupo in (barras1, barras2):
        for barra in grupo:
            altura = barra.get_height()
            eixo.text(barra.get_x() + barra.get_width() / 2, altura + 1, f"{altura:.2f}%".replace(".", ","), ha="center", fontsize=9)
    figura.tight_layout()
    salvar_figura(figura, pasta_saida / "11_cenario_atual_vs_otimizado.png")

    figura, eixo = plt.subplots(figsize=(9, 5.5))
    receitas = [receita_atual, receita_otimizada]
    assinantes = [usuarios_premium_atual, usuarios_premium_otimizado]
    barras = eixo.bar(["Cenário atual", "Cenário otimizado"], receitas)
    eixo.set_title("Impacto financeiro — receita mensal estimada", fontsize=15, fontweight="bold")
    eixo.set_ylabel("Receita mensal (Rs)")
    eixo.grid(axis="y", alpha=0.25)
    eixo.ticklabel_format(axis="y", style="plain")
    for barra, valor, quantidade in zip(barras, receitas, assinantes):
        texto_valor = moeda(valor)
        texto_qtd = f"{quantidade:,.0f} assinantes esperados".replace(",", ".")
        eixo.text(barra.get_x() + barra.get_width() / 2, barra.get_height(), f"{texto_valor}\n{texto_qtd}", ha="center", va="bottom", fontsize=9)
    eixo.margins(y=0.25)
    figura.tight_layout()
    salvar_figura(figura, pasta_saida / "12_impacto_financeiro.png")

    linhas_perfis = []
    for nome in nomes_perfis:
        resultado = resultados_perfis[nome]
        linhas_perfis.append([
            "Ouvintes frequentes" if nome == "Ouvintes frequentes" else "Ouvintes ocasionais/\nnão ouvintes",
            str(resultado["participantes"]),
            str(resultado["yes"]),
            str(resultado["no"]),
            percentual(resultado["percentual_yes"]),
            percentual(float(resultado["B"][0, 0])),
            percentual(float(resultado["B"][0, 1])),
        ])
    salvar_tabela_png(
        "13_tabela_comparativa_perfis.png",
        "Tabela comparativa dos perfis",
        ["Perfil", "Participantes", "Yes", "No", "Intenção\nPremium", "Absorção\nPremium", "Absorção Free\nResistente"],
        linhas_perfis,
        pasta_saida,
    )

    linhas_financeiras = [
        ["Atual", percentual(float(B_atual[0, 0])), f"{usuarios_premium_atual:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."), moeda(receita_atual)],
        ["Otimizado", percentual(float(B_otimizado[0, 0])), f"{usuarios_premium_otimizado:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."), moeda(receita_otimizada)],
    ]
    salvar_tabela_png(
        "14_tabela_impacto_financeiro.png",
        "Projeção financeira mensal para 10.000 usuários",
        ["Cenário", "Absorção Premium", "Assinantes esperados", "Receita mensal estimada"],
        linhas_financeiras,
        pasta_saida,
    )


def main() -> None:
    caminho_excel = localizar_planilha()
    pasta_saida = localizar_pasta_outputs()

    print("=" * 72)
    print("ANÁLISE DE SEGMENTAÇÃO, CENÁRIO OTIMIZADO E IMPACTO FINANCEIRO")
    print("=" * 72)
    print(f"Base utilizada: {caminho_excel}")
    print(f"Pasta das imagens: {pasta_saida}")

    df = pd.read_excel(caminho_excel)
    colunas_necessarias = [COL_PLANO, COL_TEMPO, COL_FREQUENCIA_PODCAST, COL_INTENCAO]
    ausentes = [coluna for coluna in colunas_necessarias if coluna not in df.columns]
    if ausentes:
        raise KeyError(f"Colunas não encontradas na planilha: {ausentes}")

    for coluna in colunas_necessarias:
        df[coluna] = df[coluna].astype("string").str.strip()

    free_novatos = df.loc[
        (df[COL_PLANO] == PLANO_FREE)
        & (df[COL_TEMPO] == TEMPO_FREE_NOVATO)
    ].copy()

    print(f"\nTotal de registros na base: {len(df)}")
    print(f"Total de Free Novatos encontrados: {len(free_novatos)}")

    categorias_frequentes = {"Daily", "Several times a week"}
    categorias_ocasionais = {"Once a week", "Rarely", "Never"}
    perfis = {
        "Ouvintes frequentes": categorias_frequentes,
        "Ouvintes ocasionais/não ouvintes": categorias_ocasionais,
    }

    resultados_perfis = {}
    linhas_comparacao = []

    print("\n" + "-" * 72)
    print("TAREFA 1 — SEGMENTAÇÃO DOS PERFIS")
    print("-" * 72)

    for nome_perfil, categorias in perfis.items():
        grupo = free_novatos.loc[
            free_novatos[COL_FREQUENCIA_PODCAST].isin(categorias)
        ].copy()
        quantidade = len(grupo)
        respostas = grupo[COL_INTENCAO].value_counts(dropna=True)
        quantidade_yes = int(respostas.get("Yes", 0))
        quantidade_no = int(respostas.get("No", 0))
        respostas_validas = quantidade_yes + quantidade_no

        if quantidade == 0 or respostas_validas == 0:
            raise ValueError(
                f"O perfil '{nome_perfil}' não possui participantes ou respostas Yes/No válidas."
            )
        if respostas_validas != quantidade:
            print(
                f"AVISO: {nome_perfil}: existem {quantidade - respostas_validas} "
                "registro(s) sem resposta Yes/No válida. A proporção usa apenas respostas válidas."
            )

        percentual_yes = quantidade_yes / respostas_validas
        percentual_no = quantidade_no / respostas_validas
        cadeia = calcular_cadeia(percentual_yes)
        resultados_perfis[nome_perfil] = {
            "participantes": quantidade,
            "yes": quantidade_yes,
            "no": quantidade_no,
            "respostas_validas": respostas_validas,
            "percentual_yes": percentual_yes,
            "percentual_no": percentual_no,
            **cadeia,
        }

        print(f"\nPERFIL: {nome_perfil}")
        print(f"Participantes: {quantidade}")
        print(f"Respostas Yes: {quantidade_yes}")
        print(f"Respostas No: {quantidade_no}")
        print(f"Intenção de Premium (Yes): {percentual_yes:.2%}")
        print(f"Ausência de intenção (No): {percentual_no:.2%}")
        mostrar_matriz("Matriz de transição P", cadeia["P"])
        mostrar_matriz("Matriz fundamental N", cadeia["N"])
        mostrar_matriz("Matriz R", cadeia["R"])
        mostrar_matriz("Probabilidades finais de absorção B = N x R", cadeia["B"])
        print(f"Tempo médio até absorção: {cadeia['ciclos']:.4f} ciclos")

        linhas_comparacao.append(
            {
                "Perfil": nome_perfil,
                "Participantes": quantidade,
                "Yes": quantidade_yes,
                "No": quantidade_no,
                "Intenção Premium (%)": percentual_yes * 100,
                "Absorção Premium (%)": float(cadeia["B"][0, 0]) * 100,
                "Absorção Free Resistente (%)": float(cadeia["B"][0, 1]) * 100,
            }
        )

    participantes_segmentados = sum(r["participantes"] for r in resultados_perfis.values())
    print(f"\nParticipantes classificados: {participantes_segmentados} de {len(free_novatos)}")
    if participantes_segmentados != len(free_novatos):
        print("AVISO: verifique categorias de frequência ausentes ou não classificadas.")

    tabela_perfis = pd.DataFrame(linhas_comparacao)
    print("\nTABELA COMPARATIVA DOS PERFIS:")
    print(tabela_perfis.to_string(index=False))

    print("\n" + "-" * 72)
    print("TAREFA 2 — CENÁRIO ATUAL VERSUS CENÁRIO OTIMIZADO")
    print("-" * 72)

    P_otimizado = P_ATUAL.copy()
    P_otimizado[0, 1] += 0.10
    P_otimizado[0, 2] -= 0.10
    if P_otimizado[0, 2] < 0 or not np.isclose(P_otimizado[0].sum(), 1.0):
        raise ValueError("A matriz otimizada ficou inválida.")

    Q_atual = P_ATUAL[:1, :1]
    R_atual = P_ATUAL[:1, 1:]
    N_atual = np.linalg.inv(np.eye(1) - Q_atual)
    B_atual = N_atual @ R_atual

    Q_otimizado = P_otimizado[:1, :1]
    R_otimizado = P_otimizado[:1, 1:]
    N_otimizado = np.linalg.inv(np.eye(1) - Q_otimizado)
    B_otimizado = N_otimizado @ R_otimizado

    mostrar_matriz("Matriz P — cenário atual", P_ATUAL)
    mostrar_matriz("Matriz fundamental N — cenário atual", N_atual)
    mostrar_matriz("Probabilidades finais B — cenário atual", B_atual)
    mostrar_matriz("Matriz P — cenário otimizado", P_otimizado)
    mostrar_matriz("Matriz fundamental N — cenário otimizado", N_otimizado)
    mostrar_matriz("Probabilidades finais B — cenário otimizado", B_otimizado)

    prob_premium_atual = float(B_atual[0, 0])
    prob_premium_otimizado = float(B_otimizado[0, 0])
    diferenca_pp = (prob_premium_otimizado - prob_premium_atual) * 100
    print(f"\nAbsorção Premium atual: {prob_premium_atual:.2%}")
    print(f"Absorção Premium otimizada: {prob_premium_otimizado:.2%}")
    print(f"Aumento na probabilidade final de Premium: {diferenca_pp:.2f} pontos percentuais")
    print(f"Tempo médio até absorção: {float(N_atual.sum()):.4f} ciclos")

    print("\n" + "-" * 72)
    print("TAREFA 3 — IMPACTO FINANCEIRO")
    print("-" * 72)

    usuarios_premium_atual = QUANTIDADE_PROJETADA * prob_premium_atual
    usuarios_premium_otimizado = QUANTIDADE_PROJETADA * prob_premium_otimizado
    receita_atual = usuarios_premium_atual * PRECO_INDIVIDUAL
    receita_otimizada = usuarios_premium_otimizado * PRECO_INDIVIDUAL
    diferenca_receita = receita_otimizada - receita_atual

    print(f"Usuários projetados: {QUANTIDADE_PROJETADA:,}")
    print(f"Preço hipotético do Individual: {moeda(PRECO_INDIVIDUAL)} por mês")
    print(f"Cenário atual: {usuarios_premium_atual:,.2f} assinantes; {moeda(receita_atual)}/mês")
    print(f"Cenário otimizado: {usuarios_premium_otimizado:,.2f} assinantes; {moeda(receita_otimizada)}/mês")
    print(f"Receita mensal adicional estimada: {moeda(diferenca_receita)}")

    perfil_frequente = resultados_perfis["Ouvintes frequentes"]
    perfil_ocasional = resultados_perfis["Ouvintes ocasionais/não ouvintes"]
    diferenca_intencao = (
        perfil_frequente["percentual_yes"] - perfil_ocasional["percentual_yes"]
    ) * 100

    print("\n" + "-" * 72)
    print("ESTRATÉGIA DE NEGÓCIOS E LIMITAÇÕES")
    print("-" * 72)
    print(
        f"O perfil frequente apresentou {perfil_frequente['percentual_yes']:.2%} de intenção, "
        f"contra {perfil_ocasional['percentual_yes']:.2%} no perfil ocasional."
    )
    print(f"Diferença: {diferenca_intencao:.2f} pontos percentuais.")
    print(
        "Recomendação: testar campanha direcionada aos ouvintes frequentes, sem excluir "
        "os ocasionais, que representam a maior parte da amostra."
    )
    print(
        "Limitações: amostra de 84 Free Novatos; Yes/No é intenção declarada; "
        "permanência de 70% é hipótese; duração dos ciclos não especificada; "
        "receita não desconta custos, impostos, taxas ou cancelamentos."
    )

    gerar_visualizacoes(
        pasta_saida=pasta_saida,
        resultados_perfis=resultados_perfis,
        P_atual=P_ATUAL,
        P_otimizado=P_otimizado,
        N_atual=N_atual,
        B_atual=B_atual,
        B_otimizado=B_otimizado,
        tabela_perfis=tabela_perfis,
        usuarios_premium_atual=usuarios_premium_atual,
        usuarios_premium_otimizado=usuarios_premium_otimizado,
        receita_atual=receita_atual,
        receita_otimizada=receita_otimizada,
    )

    print("\nAnálise concluída!")
    print(f"As imagens foram salvas na pasta: {pasta_saida}")


if __name__ == "__main__":
    main()
