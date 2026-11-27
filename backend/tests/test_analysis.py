"""Testes da Spec 0007 — Dashboard de análise de datasets.

Critérios de aceite:
- `GET /analysis/iris` devolve a base de demonstração (150 linhas, 5 colunas).
- `POST /analysis/upload` analisa CSV e XLSX enviados.
- Formato inválido ou arquivo ilegível retorna 400 com mensagem amigável.
"""

IRIS_URL = "/analysis/iris"
UPLOAD_URL = "/analysis/upload"
UNSUPPORTED_FILE = "Formato não suportado. Envie um arquivo .csv ou .xlsx."

import numpy as np

from app.core.analysis import build_histogram


class TestIris:
    def test_iris_devolve_resumo_esperado(self, client):
        response = client.get(IRIS_URL)

        assert response.status_code == 200
        body = response.json()
        assert body["source"] == "iris"
        assert body["filename"] == "iris.csv"
        assert body["rows"] == 150
        assert body["columns"] == 5
        assert body["column_names"] == [
            "sepal_length",
            "sepal_width",
            "petal_length",
            "petal_width",
            "species",
        ]
        assert body["missing_cells"] == 0
        # A base Iris clássica tem exatamente 1 par de linhas idênticas
        # (índices 101 e 142, ambas virginica 5.8/2.7/5.1/1.9).
        assert body["duplicate_rows"] == 1

    def test_iris_perfis_numericos_e_texto(self, client):
        body = client.get(IRIS_URL).json()
        profiles = {profile["name"]: profile for profile in body["profiles"]}

        sepal = profiles["sepal_length"]
        assert sepal["kind"] == "number"
        assert sepal["unique"] > 1
        assert sepal["min"] < sepal["mean"] < sepal["max"]
        # Faixas com bordas "redondas" cobrindo todo o intervalo.
        hist = sepal["histogram"]
        assert 5 <= len(hist) <= 12
        assert hist[0]["start"] <= sepal["min"] <= sepal["max"] <= hist[-1]["end"]
        assert sum(item["count"] for item in hist) == sepal["non_null"]
        widths = {round(item["end"] - item["start"], 6) for item in hist}
        assert len(widths) == 1

        species = profiles["species"]
        assert species["kind"] == "text"
        assert species["unique"] == 3
        top = species["top_values"]
        assert len(top) == 3
        assert {item["value"] for item in top} == {"setosa", "versicolor", "virginica"}
        assert all(item["count"] == 50 for item in top)

    def test_iris_preview_tem_10_linhas_json_safe(self, client):
        body = client.get(IRIS_URL).json()

        assert len(body["preview"]) == 10
        assert body["preview"][0]["species"] == "setosa"
        assert isinstance(body["preview"][0]["sepal_length"], float)


class TestUpload:
    def test_upload_csv_valido_retorna_analise(self, client):
        csv_content = "nome,idade\nAna,30\nBruno,25\nCarla,\n"
        response = client.post(
            UPLOAD_URL,
            files={"file": ("pessoas.csv", csv_content.encode("utf-8"), "text/csv")},
        )

        assert response.status_code == 200
        body = response.json()
        assert body["source"] == "upload"
        assert body["filename"] == "pessoas.csv"
        assert body["rows"] == 3
        assert body["columns"] == 2
        assert body["missing_cells"] == 1

        profiles = {profile["name"]: profile for profile in body["profiles"]}
        assert profiles["nome"]["kind"] == "text"
        assert profiles["idade"]["kind"] == "number"
        assert profiles["idade"]["missing"] == 1

    def test_upload_com_linhas_duplicadas_conta_duplicatas(self, client):
        csv_content = "a,b\n1,2\n1,2\n3,4\n"
        response = client.post(
            UPLOAD_URL,
            files={"file": ("dup.csv", csv_content.encode("utf-8"), "text/csv")},
        )

        assert response.status_code == 200
        assert response.json()["duplicate_rows"] == 1

    def test_coluna_binaria_0_1_vira_barras_de_frequencia(self, client):
        """Coluna numérica com 2 valores (0/1) não gera histograma "0–1"."""
        csv_content = "ativo\n1\n0\n1\n1\n0\n"
        response = client.post(
            UPLOAD_URL,
            files={"file": ("binaria.csv", csv_content.encode("utf-8"), "text/csv")},
        )

        assert response.status_code == 200
        profile = response.json()["profiles"][0]
        assert profile["kind"] == "number"
        assert profile["histogram"] == []
        assert len(profile["top_values"]) == 2
        counts = {item["value"]: item["count"] for item in profile["top_values"]}
        assert counts == {"1": 3, "0": 2}

    def test_upload_xlsx_valido_retorna_analise(self, client):
        import io

        import pandas as pd

        buffer = io.BytesIO()
        pd.DataFrame({"x": [1, 2, 3], "y": ["a", "b", "c"]}).to_excel(
            buffer, index=False, engine="openpyxl"
        )
        response = client.post(
            UPLOAD_URL,
            files={"file": ("dados.xlsx", buffer.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )

        assert response.status_code == 200
        body = response.json()
        assert body["rows"] == 3
        assert body["columns"] == 2

    def test_formato_invalido_retorna_erro_amigavel(self, client):
        response = client.post(
            UPLOAD_URL,
            files={"file": ("imagem.png", b"nao-e-planilha", "image/png")},
        )

        assert response.status_code == 400
        assert response.json()["detail"] == UNSUPPORTED_FILE

    def test_conteudo_ilegivel_retorna_erro_amigavel(self, client):
        response = client.post(
            UPLOAD_URL,
            files={"file": ("quebrado.csv", b"\x00\x01\x02\x03", "text/csv")},
        )

        assert response.status_code == 400
        assert isinstance(response.json()["detail"], str)


class TestHistograma:
    """Bordas legíveis do histograma (build_histogram)."""

    def test_coluna_inteira_gera_bordas_inteiras(self):
        # Idades 18..85: nenhuma borda quebrada como "22.7".
        values = np.arange(18, 86)
        hist = build_histogram(values, bins=10)

        assert len(hist) >= 5
        assert all(
            float(item["start"]).is_integer() and float(item["end"]).is_integer()
            for item in hist
        )
        assert hist[0]["start"] <= 18
        assert hist[-1]["end"] >= 85
        assert sum(item["count"] for item in hist) == len(values)
        # Largura constante ao longo do histograma.
        widths = {item["end"] - item["start"] for item in hist}
        assert len(widths) == 1

    def test_intervalo_inteiro_pequeno_tem_uma_barra_por_valor(self):
        # Notas 0..10: os dois maiores valores não podem cair na mesma barra.
        values = np.array([0, 0, 5, 9, 9, 10, 10, 10])
        hist = build_histogram(values, bins=10)

        assert [item["start"] for item in hist] == list(range(11))
        assert all(item["start"] == item["end"] for item in hist)
        assert (hist[9]["count"], hist[10]["count"]) == (2, 3)
        assert sum(item["count"] for item in hist) == len(values)

    def test_coluna_decimal_usa_largura_redonda(self):
        values = np.linspace(4.3, 7.9, 150)
        hist = build_histogram(values, bins=10)

        widths = {round(item["end"] - item["start"], 6) for item in hist}
        assert len(widths) == 1
        width = widths.pop()
        # Largura da forma m × 10^k com m em {1, 2, 2.5, 5, 10}.
        mantissa = width / (10 ** np.floor(np.log10(width)))
        assert any(abs(mantissa - m) < 1e-9 for m in (1, 2, 2.5, 5, 10))
        assert hist[0]["start"] <= values.min()
        assert hist[-1]["end"] >= values.max()
        assert sum(item["count"] for item in hist) == len(values)

