"""Testes das Specs 0056 (persistência) e 0057 (exportação customizada).

Critérios de aceite:
- `POST /datasets` persiste o arquivo e devolve metadados + análise;
  `GET /datasets` lista as bases e `GET /datasets/{id}/analysis` repete a análise.
- `POST /datasets/iris` cria uma vez só a base demo (reutiliza nas seguintes).
- `POST /datasets/{id}/query` aplica colunas + filtros com a mesma lógica do export.
- `POST /datasets/{id}/export` devolve CSV/XLSX com Content-Disposition.
- Presets de exportação são criados, listados e removidos.
- Coluna inexistente ou filtro inválido retorna 400 com mensagem amigável.
"""

import io

import pandas as pd

DATASETS_URL = "/datasets"
UNSUPPORTED_FILE = "Formato não suportado. Envie um arquivo .csv ou .xlsx."

CSV_PESSOAS = "nome,idade,estado\nAna,30,SP\nBruno,25,RJ\nCarla,40,SP\nDiego,,MG\n"


def _upload(client, filename="pessoas.csv", content=CSV_PESSOAS.encode("utf-8")):
    """Envia um arquivo e devolve a resposta do POST /datasets."""
    return client.post(
        DATASETS_URL,
        files={"file": (filename, content, "text/csv")},
    )


def _uploaded_id(client) -> int:
    """Faz upload de uma base padrão e devolve o id do dataset."""
    response = _upload(client)
    assert response.status_code == 201
    return response.json()["dataset"]["id"]


class TestPersistencia:
    def test_upload_persiste_e_devolve_metadados_e_analise(self, client):
        response = _upload(client)

        assert response.status_code == 201
        body = response.json()
        dataset = body["dataset"]
        assert dataset["filename"] == "pessoas.csv"
        assert dataset["format"] == "csv"
        assert dataset["source"] == "upload"
        assert dataset["row_count"] == 4
        assert dataset["column_count"] == 3
        assert dataset["column_names"] == ["nome", "idade", "estado"]
        # A análise vem no mesmo payload, pronta para a UI.
        assert body["analysis"]["rows"] == 4
        assert body["analysis"]["duplicate_rows"] == 0

    def test_listagem_mostra_bases_salvas(self, client):
        dataset_id = _uploaded_id(client)

        response = client.get(DATASETS_URL)

        assert response.status_code == 200
        listed = response.json()
        assert len(listed) == 1
        assert listed[0]["id"] == dataset_id

    def test_analysis_do_dataset_repete_o_upload(self, client):
        dataset_id = _uploaded_id(client)

        response = client.get(f"{DATASETS_URL}/{dataset_id}/analysis")

        assert response.status_code == 200
        body = response.json()
        assert body["source"] == "upload"
        assert body["rows"] == 4
        assert body["column_names"] == ["nome", "idade", "estado"]

    def test_dataset_inexistente_retorna_404(self, client):
        response = client.get(f"{DATASETS_URL}/999")

        assert response.status_code == 404
        assert response.json()["detail"] == "Dataset não encontrado."

    def test_upload_formato_invalido_retorna_erro_amigavel(self, client):
        response = _upload(client, filename="imagem.png", content=b"nao-e-planilha")

        assert response.status_code == 400
        assert response.json()["detail"] == UNSUPPORTED_FILE

    def test_delete_remove_dataset(self, client):
        dataset_id = _uploaded_id(client)

        response = client.delete(f"{DATASETS_URL}/{dataset_id}")

        assert response.status_code == 204
        assert client.get(f"{DATASETS_URL}/{dataset_id}").status_code == 404
        assert client.get(DATASETS_URL).json() == []

    def test_iris_persiste_uma_unica_vez(self, client):
        primeira = client.post(f"{DATASETS_URL}/iris")
        segunda = client.post(f"{DATASETS_URL}/iris")

        assert primeira.status_code == 201
        assert segunda.status_code == 201
        # Reutiliza a base demo em vez de duplicar a cada clique.
        assert primeira.json()["dataset"]["id"] == segunda.json()["dataset"]["id"]
        assert len(client.get(DATASETS_URL).json()) == 1
        assert primeira.json()["analysis"]["rows"] == 150


class TestConsulta:
    def test_query_devolve_amostra_e_total(self, client):
        dataset_id = _uploaded_id(client)

        response = client.post(f"{DATASETS_URL}/{dataset_id}/query", json={})

        assert response.status_code == 200
        body = response.json()
        assert body["total_rows"] == 4
        assert body["truncated"] is False
        assert body["columns"] == ["nome", "idade", "estado"]
        assert len(body["rows"]) == 4

    def test_query_com_filtro_e_colunas_selecionadas(self, client):
        dataset_id = _uploaded_id(client)

        response = client.post(
            f"{DATASETS_URL}/{dataset_id}/query",
            json={
                "columns": ["nome", "estado"],
                "filters": [{"column": "estado", "op": "eq", "value": "SP"}],
            },
        )

        assert response.status_code == 200
        body = response.json()
        assert body["total_rows"] == 2
        assert body["columns"] == ["nome", "estado"]
        assert {row["nome"] for row in body["rows"]} == {"Ana", "Carla"}

    def test_query_filtro_numerico_between(self, client):
        dataset_id = _uploaded_id(client)

        response = client.post(
            f"{DATASETS_URL}/{dataset_id}/query",
            json={
                "filters": [
                    {"column": "idade", "op": "between", "min_value": 26, "max_value": 40}
                ]
            },
        )

        assert response.status_code == 200
        assert response.json()["total_rows"] == 2  # Ana (30) e Carla (40)

    def test_query_coluna_inexistente_retorna_400(self, client):
        dataset_id = _uploaded_id(client)

        response = client.post(
            f"{DATASETS_URL}/{dataset_id}/query",
            json={"filters": [{"column": "telefone", "op": "eq", "value": "1"}]},
        )

        assert response.status_code == 400
        assert "telefone" in response.json()["detail"]

    def test_query_filtro_sem_valor_retorna_422(self, client):
        dataset_id = _uploaded_id(client)

        response = client.post(
            f"{DATASETS_URL}/{dataset_id}/query",
            json={"filters": [{"column": "estado", "op": "eq"}]},
        )

        assert response.status_code == 422


class TestExportacao:
    def test_export_csv_com_colunas_e_filtro(self, client):
        dataset_id = _uploaded_id(client)

        response = client.post(
            f"{DATASETS_URL}/{dataset_id}/export",
            json={
                "format": "csv",
                "columns": ["nome", "estado"],
                "filters": [{"column": "estado", "op": "eq", "value": "SP"}],
            },
        )

        assert response.status_code == 200
        assert "attachment" in response.headers["content-disposition"]
        assert response.headers["x-row-count"] == "2"
        # utf-8-sig (BOM) para o Excel abrir acentos corretamente.
        text = response.content.decode("utf-8-sig")
        lines = text.strip().splitlines()
        assert lines[0] == "nome,estado"
        assert len(lines) == 3  # cabeçalho + 2 linhas filtradas
        assert "Bruno" not in text

    def test_export_xlsx_gera_planilha_valida(self, client):
        dataset_id = _uploaded_id(client)

        response = client.post(
            f"{DATASETS_URL}/{dataset_id}/export",
            json={"format": "xlsx", "filters": [{"column": "idade", "op": "gt", "value": 25}]},
        )

        assert response.status_code == 200
        assert response.headers["x-row-count"] == "2"
        df = pd.read_excel(io.BytesIO(response.content), engine="openpyxl")
        assert list(df.columns) == ["nome", "idade", "estado"]
        assert set(df["nome"]) == {"Ana", "Carla"}

    def test_export_coluna_inexistente_retorna_400(self, client):
        dataset_id = _uploaded_id(client)

        response = client.post(
            f"{DATASETS_URL}/{dataset_id}/export",
            json={"columns": ["inexistente"]},
        )

        assert response.status_code == 400
        assert "inexistente" in response.json()["detail"]


class TestPresets:
    def test_criar_listar_e_remover_preset(self, client):
        dataset_id = _uploaded_id(client)
        payload = {
            "name": "SP sem idade",
            "columns": ["nome", "estado"],
            "filters": [{"column": "estado", "op": "eq", "value": "SP"}],
            "format": "csv",
        }

        created = client.post(f"{DATASETS_URL}/{dataset_id}/presets", json=payload)
        assert created.status_code == 201
        preset_id = created.json()["id"]

        listed = client.get(f"{DATASETS_URL}/{dataset_id}/presets")
        assert listed.status_code == 200
        assert len(listed.json()) == 1
        assert listed.json()[0]["name"] == "SP sem idade"
        assert listed.json()[0]["filters"][0]["op"] == "eq"

        deleted = client.delete(f"{DATASETS_URL}/{dataset_id}/presets/{preset_id}")
        assert deleted.status_code == 204
        assert client.get(f"{DATASETS_URL}/{dataset_id}/presets").json() == []

    def test_preset_de_outro_dataset_retorna_404(self, client):
        dataset_id = _uploaded_id(client)
        created = client.post(
            f"{DATASETS_URL}/{dataset_id}/presets",
            json={"name": "único", "format": "csv"},
        )
        preset_id = created.json()["id"]
        outro_id = _uploaded_id(client)

        response = client.delete(f"{DATASETS_URL}/{outro_id}/presets/{preset_id}")

        assert response.status_code == 404


class TestCompartilhamento:
    """Spec 0059 — toda base é visível; só o dono altera."""

    def _publish(self, client, description="Análise das idades por estado") -> int:
        response = client.post(
            DATASETS_URL,
            files={"file": ("pessoas.csv", CSV_PESSOAS.encode("utf-8"), "text/csv")},
            data={"description": description},
        )
        assert response.status_code == 201
        return response.json()["dataset"]["id"]

    def test_outro_usuario_ve_analisa_e_exporta(self, client, other_headers):
        dataset_id = self._publish(client)

        listed = client.get(DATASETS_URL, headers=other_headers).json()
        assert listed[0]["description"] == "Análise das idades por estado"
        assert listed[0]["owner"]["name"] == "Ana Souza"
        assert "email" not in listed[0]["owner"]
        assert listed[0]["is_owner"] is False
        base = f"{DATASETS_URL}/{dataset_id}"
        assert client.get(f"{base}/analysis", headers=other_headers).status_code == 200
        export = client.post(f"{base}/export", json={}, headers=other_headers)
        assert export.status_code == 200

    def test_outro_usuario_nao_edita_nem_remove(self, client, other_headers):
        url = f"{DATASETS_URL}/{self._publish(client)}"

        patched = client.patch(url, json={"description": "x"}, headers=other_headers)
        assert patched.status_code == 403
        assert client.delete(url, headers=other_headers).status_code == 403
        assert client.get(url).status_code == 200

    def test_dono_edita_a_analise(self, client):
        url = f"{DATASETS_URL}/{self._publish(client)}"

        response = client.patch(url, json={"description": "  Nova análise  "})

        assert response.json()["description"] == "Nova análise"

    def test_escopo_mine_e_busca_sem_acento(self, client, other_headers):
        self._publish(client)

        mine = client.get(f"{DATASETS_URL}?scope=mine", headers=other_headers)
        assert mine.json() == []
        for term in ["analise", "ESTADO", "ana souza", "pessoas"]:
            found = client.get(DATASETS_URL, params={"q": term}, headers=other_headers)
            assert len(found.json()) == 1, term
        assert client.get(DATASETS_URL, params={"q": "inexistente"}).json() == []

    def test_comentarios_e_permissoes(self, client, other_headers):
        dataset_id = self._publish(client)
        url = f"{DATASETS_URL}/{dataset_id}/comments"

        created = client.post(url, json={"body": "Boa base!"}, headers=other_headers)
        assert created.status_code == 201
        assert created.json()["author"]["name"] == "Bruno Lima"
        own = client.post(url, json={"body": "Obrigada"}).json()

        assert [item["body"] for item in client.get(url).json()] == ["Boa base!", "Obrigada"]
        assert client.get(f"{DATASETS_URL}/{dataset_id}").json()["comment_count"] == 2
        # Quem não é autor do comentário nem dono da base não exclui.
        assert client.delete(f"{url}/{own['id']}", headers=other_headers).status_code == 403
        # O dono da base pode moderar.
        assert client.delete(f"{url}/{created.json()['id']}").status_code == 204

    def test_comentario_vazio_retorna_422(self, client):
        url = f"{DATASETS_URL}/{self._publish(client)}/comments"
        assert client.post(url, json={"body": "   "}).status_code == 422

    def test_presets_sao_privados(self, client, other_headers):
        url = f"{DATASETS_URL}/{self._publish(client)}/presets"
        preset_id = client.post(url, json={"name": "meu", "format": "csv"}).json()["id"]

        assert client.get(url, headers=other_headers).json() == []
        assert client.delete(f"{url}/{preset_id}", headers=other_headers).status_code == 404

    def test_iris_nao_pode_ser_removida(self, client):
        dataset = client.post(f"{DATASETS_URL}/iris").json()["dataset"]

        assert dataset["owner"] is None
        assert client.delete(f"{DATASETS_URL}/{dataset['id']}").status_code == 403

    def test_planilha_que_quebra_a_analise_nao_e_publicada(self, client, monkeypatch):
        def broken(*_args, **_kwargs):
            raise ValueError("falha na análise")

        monkeypatch.setattr("app.routers.datasets.analyze_dataframe", broken)

        response = _upload(client)

        assert response.status_code == 400
        assert client.get(DATASETS_URL).json() == []

    def test_export_nao_entrega_formulas(self, client):
        content = b'texto,valor\n=1+1,-5\n"@SOMA(A1)",2\n'
        dataset_id = _upload(client, content=content).json()["dataset"]["id"]
        url = f"{DATASETS_URL}/{dataset_id}/export"

        csv_text = client.post(url, json={}).content.decode("utf-8-sig")
        assert "'=1+1,-5" in csv_text
        assert "'@SOMA(A1)" in csv_text

        xlsx = client.post(url, json={"format": "xlsx"}).content
        from openpyxl import load_workbook

        cell = load_workbook(io.BytesIO(xlsx)).active["A2"]
        assert (cell.value, cell.data_type) == ("=1+1", "s")
