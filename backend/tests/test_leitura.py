"""Leitura de planilhas, filtros e dados dos gráficos (Specs 0007/0057/0060)."""

import json
from io import BytesIO

import numpy as np
import pandas as pd
import pytest

from app.core.analysis import analyze_dataframe, build_box, build_histogram
from app.core.files import read_table
from app.core.query import QueryError, apply_filters
from app.schemas.analysis import DatasetAnalysis
from app.schemas.dataset import DatasetFilter


def ler(texto: str, codificacao: str = "utf-8") -> pd.DataFrame:
    return read_table(texto.encode(codificacao), "dados.csv")


def analisar(df: pd.DataFrame) -> DatasetAnalysis:
    return DatasetAnalysis.model_validate(
        analyze_dataframe(df, source="upload", filename="dados.csv")
    )


class TestCsv:
    def test_ponto_e_virgula_com_virgula_decimal(self):
        df = ler("nome;nota;altura\nAna;7,5;1,70\nBia;8;1,65\n")
        assert list(df.columns) == ["nome", "nota", "altura"]
        assert df["nota"].tolist() == [7.5, 8.0]
        assert df["altura"].sum() == pytest.approx(3.35)

    def test_milhar_com_ponto(self):
        df = ler("item;preco;estoque\na;1.234,56;1.000\nb;-2,00;250\nc;;12.500\n")
        assert df["preco"].dropna().tolist() == [1234.56, -2.0]
        assert df["estoque"].tolist() == [1000, 250, 12500]

    def test_ponto_decimal_sem_virgula_fica_como_esta(self):
        df = ler("a;b\n1.500;x\n2.250;y\n")
        assert df["a"].tolist() == [1.5, 2.25]

    def test_csv_com_virgula_continua_igual(self):
        df = ler('a,b,texto\n1,2.5,"x; y"\n3,4.0,"1,234"\n')
        assert list(df.columns) == ["a", "b", "texto"]
        assert df["b"].tolist() == [2.5, 4.0]
        assert df["texto"].tolist() == ["x; y", "1,234"]

    def test_cabecalho_com_virgula_em_arquivo_ponto_e_virgula(self):
        df = ler("preço, em R$;qtd\n10,50;3\n7,25;4\n")
        assert list(df.columns) == ["preço, em R$", "qtd"]
        assert df.iloc[:, 0].tolist() == [10.5, 7.25]

    def test_tabulacao_e_latin1(self):
        df = ler("cidade\tpopulação\nSão Paulo\t10\n", "latin-1")
        assert list(df.columns) == ["cidade", "população"]

    def test_coluna_unica(self):
        assert ler("valor\n7,5\n8,0\n")["valor"].tolist() == [7.5, 8.0]
        assert ler("nome\nAna\nBia\n")["nome"].tolist() == ["Ana", "Bia"]

    def test_planilha_vazia_continua_recusada(self):
        with pytest.raises(ValueError):
            ler("a;b\n")


class TestFiltroBooleano:
    @pytest.mark.parametrize("valor", ["true", "True", "verdadeiro", "sim", "1", True, 1.0])
    def test_aceita_verdadeiro(self, valor):
        df = pd.DataFrame({"ativo": [True, False, True]})
        filtro = DatasetFilter(column="ativo", op="eq", value=valor)
        assert len(apply_filters(df, [filtro])) == 2

    def test_diferente_ignora_vazios(self):
        df = ler("ativo,n\ntrue,1\n,2\nfalse,3\n")
        igual = apply_filters(df, [DatasetFilter(column="ativo", op="eq", value="false")])
        diferente = apply_filters(df, [DatasetFilter(column="ativo", op="ne", value="false")])
        assert igual["n"].tolist() == [3]
        assert diferente["n"].tolist() == [1]
        assert analisar(df).profiles[0].kind == "boolean"

    def test_valor_invalido(self):
        df = pd.DataFrame({"ativo": [True]})
        with pytest.raises(QueryError):
            apply_filters(df, [DatasetFilter(column="ativo", op="eq", value="talvez")])


class TestDatas:
    @pytest.mark.parametrize(
        "valores",
        [
            ["05/03/2025", "25/12/2025"],
            ["25-12-2025", "01-01-2026"],
            ["25/12/2025 14:30", "01/01/2026 08:00"],
            ["12/25/2025", "01/31/2026"],
            ["2025-12-25", "2026-01-01"],
        ],
    )
    def test_reconhece_data(self, valores):
        assert analisar(pd.DataFrame({"d": valores})).profiles[0].kind == "datetime"

    def test_data_impossivel_e_texto(self):
        assert analisar(pd.DataFrame({"d": ["45/45/2025"]})).profiles[0].kind == "text"


class TestGraficos:
    def test_boxplot_marca_atipicos(self):
        box = build_box(pd.Series([1, 2, 3, 4, 5, 100], dtype=float).to_numpy())
        assert box["outlier_values"] == [100]
        assert box["whisker_high"] == 5
        assert box["whisker_low"] <= box["q1"] <= box["median"] <= box["q3"]

    def test_correlacao_e_dispersao(self):
        n = 800
        df = pd.DataFrame(
            {
                "x": range(n),
                "dobro": [2 * i for i in range(n)],
                "inverso": [-i for i in range(n)],
                "fixo": [1] * n,
                "texto": ["a"] * n,
            }
        )
        resultado = analisar(df)
        assert resultado.correlation.columns == ["x", "dobro", "inverso"]
        assert resultado.correlation.matrix[0] == [1.0, 1.0, -1.0]
        assert len(resultado.scatter.rows) == 500
        assert resultado.scatter.total_rows == n

    def test_envia_ate_50_colunas_para_escolher(self):
        df = pd.DataFrame({f"c{i}": [i, i + 1, i + 3] for i in range(55)})
        resultado = analisar(df)
        assert resultado.correlation.columns == [f"c{i}" for i in range(50)]
        assert resultado.scatter.columns == resultado.correlation.columns
        assert resultado.correlation.total_columns == 55
        assert len(resultado.scatter.rows[0]) == 50

    def test_categorias_para_colorir(self):
        df = pd.DataFrame(
            {
                "x": [1.5, 2.5, 3.5, 4.5, 5.5, 6.5],
                "y": [9.0, 7.5, 8.0, 3.5, 2.0, 1.0],
                "grupo": ["b", "a", "b", "a", "b", None],
                "ativo": [True, False, True, True, False, True],
                "classe": [0, 1, 1, 1, 0, 1],
                "codigo": ["u1", "u2", "u3", "u4", "u5", "u6"],
                "unico": ["z"] * 6,
            }
        )
        categorias = {c.name: c for c in analisar(df).scatter.categories}
        assert list(categorias) == ["grupo", "ativo", "classe"]
        assert categorias["grupo"].values == ["b", "a"]
        assert categorias["grupo"].codes == [0, 1, 0, 1, 0, None]
        assert categorias["ativo"].values == ["Verdadeiro", "Falso"]
        assert categorias["classe"].values == ["1", "0"]

    def test_categorias_acompanham_a_amostra(self):
        n = 900
        df = pd.DataFrame(
            {
                "x": range(n),
                "y": [i * 2 for i in range(n)],
                "paridade": ["par" if i % 2 == 0 else "impar" for i in range(n)],
            }
        )
        scatter = analisar(df).scatter
        categoria = scatter.categories[0]
        assert len(categoria.codes) == len(scatter.rows) == 500
        for linha, codigo in zip(scatter.rows, categoria.codes, strict=True):
            assert categoria.values[codigo] == ("par" if int(linha[0]) % 2 == 0 else "impar")

    def test_sem_relacoes_com_uma_coluna_numerica(self):
        resultado = analisar(pd.DataFrame({"x": [1, 2, 3], "t": ["a", "b", "c"]}))
        assert resultado.correlation is None
        assert resultado.scatter is None

    def test_vazios_nao_quebram(self):
        df = ler("a,b\n1.5,\n2.5,3.1\n,4.2\n9.9,5.3\n")
        resultado = analisar(df)
        assert resultado.scatter.rows[0] == [1.5, None]

    def test_xlsx_continua_lendo(self):
        buffer = BytesIO()
        pd.DataFrame({"a": [1.5, 2.5], "b": [3, 4]}).to_excel(buffer, index=False)
        assert read_table(buffer.getvalue(), "x.xlsx")["a"].tolist() == [1.5, 2.5]


class TestRotulosBooleanos:
    def test_valores_frequentes_saem_em_portugues(self):
        df = pd.DataFrame({"ativo": [True, True, False]})
        profile = analyze_dataframe(df, source="upload", filename="b.csv")["profiles"][0]
        assert [item["value"] for item in profile["top_values"]] == ["Verdadeiro", "Falso"]


class TestNumerosExtremos:
    """Planilhas que antes travavam ou derrubavam a análise."""

    def _analisa(self, csv_text: str) -> dict:
        df = read_table(csv_text.encode(), "extremos.csv")
        payload = analyze_dataframe(df, source="upload", filename="extremos.csv")
        result = DatasetAnalysis.model_validate(payload).model_dump(mode="json")
        json.dumps(result, allow_nan=False)  # é assim que a API responde
        return result

    @pytest.mark.parametrize(
        "values",
        [
            [1_000_000_000_000_000_000 + 3 * i for i in range(50)],
            [1_700_000_000_000.001, 1_700_000_000_000.002, 1_700_000_000_000.003],
            [1e-12, 2e-12, 5e-12, 9e-12],
            [1e-8, 4e-8, 9e-8],
        ],
    )
    def test_histograma_termina_e_conta_tudo(self, values):
        hist = build_histogram(np.array(values, dtype=float))
        assert 1 <= len(hist) <= 20
        assert sum(item["count"] for item in hist) == len(values)
        assert all(item["start"] < item["end"] for item in hist)

    def test_infinito_nao_derruba_a_analise(self):
        result = self._analisa("x,y\n1.5,2\ninf,3\n2.5,4\n-inf,5\n")
        x = result["profiles"][0]
        assert (x["min"], x["max"]) == (1.5, 2.5)
        assert [row["x"] for row in result["preview"]] == [1.5, "inf", 2.5, "-inf"]

    def test_numeros_gigantes_nao_geram_json_invalido(self):
        result = self._analisa("x\n" + "".join(f"{i}e300\n" for i in range(1, 30)))
        assert result["profiles"][0]["std"] is None

    def test_valores_minusculos_nao_viram_zero(self):
        result = self._analisa("p,q\n1e-12,1\n2e-12,2\n5e-12,3\n9e-12,4\n7e-12,9\n")
        p = result["profiles"][0]
        assert p["min"] == 1e-12 and p["box"]["median"] == 5e-12
        assert result["scatter"]["rows"][0][0] == 1e-12
