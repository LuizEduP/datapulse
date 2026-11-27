"""Testes da Spec 0062 — publicação: lista de e-mails, servidor único e PostgreSQL."""

import io
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.config import settings
from app.server import create_server

BACKEND = Path(__file__).resolve().parents[1]
CLAIMS = {
    "sub": "google-123",
    "email": "Carla@Example.com",
    "email_verified": True,
    "name": "Carla Dias",
}


@pytest.fixture()
def google_login(anon_client, monkeypatch):
    monkeypatch.setattr(settings, "google_client_id", "teste.apps.googleusercontent.com")
    monkeypatch.setattr("app.routers.auth.verify_google_token", lambda _token: dict(CLAIMS))
    return lambda: anon_client.post("/auth/google", json={"credential": "token"})


class TestListaDeEmails:
    @pytest.mark.parametrize(
        "allowed",
        [
            "",
            "  ",
            "carla@example.com",
            "ana@x.com, CARLA@EXAMPLE.COM",
            "ana@x.com;@example.com",
            '"carla@example.com"',
        ],
    )
    def test_quem_esta_liberado_entra(self, google_login, monkeypatch, allowed):
        monkeypatch.setattr(settings, "allowed_emails", allowed)
        assert google_login().status_code == 200

    @pytest.mark.parametrize(
        "allowed", ["ana@x.com", "@x.com", "@ample.com", "rla@example.com"]
    )
    def test_quem_esta_fora_da_lista_nao_entra(self, google_login, monkeypatch, allowed):
        monkeypatch.setattr(settings, "allowed_emails", allowed)
        response = google_login()
        assert response.status_code == 403
        assert "não está autorizado" in response.json()["detail"]

    def test_sair_da_lista_encerra_a_sessao(self, client, monkeypatch):
        assert client.get("/datasets").status_code == 200
        monkeypatch.setattr(settings, "allowed_emails", "outra@pessoa.com")
        assert client.get("/datasets").status_code == 401


class TestServidorUnico:
    @pytest.fixture()
    def site(self, tmp_path):
        (tmp_path / "assets").mkdir()
        (tmp_path / "index.html").write_text("<title>DataPulse</title>", encoding="utf-8")
        (tmp_path / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
        return TestClient(create_server(tmp_path))

    @pytest.mark.parametrize("url", ["/", "/login", "/qualquer/tela"])
    def test_telas_abrem_o_site(self, site, url):
        response = site.get(url)
        assert response.status_code == 200
        assert "DataPulse" in response.text

    def test_arquivos_do_site(self, site):
        assert "console.log" in site.get("/assets/app.js").text
        assert site.get("/assets/sumiu.js").status_code == 404

    def test_api_fica_em_api(self, site, anon_client):
        assert "google_client_id" in site.get("/api/auth/config").json()
        assert site.get("/api/datasets").status_code == 401
        assert site.get("/api/rota-que-nao-existe").status_code == 404

    def test_health(self, site):
        assert site.get("/health").json()["status"] == "ok"


class TestTextosQueOPostgresRecusaria:
    CSV = b"a,b\n1,2\n3,4\n"

    def _upload(self, client, filename, description=""):
        return client.post(
            "/datasets",
            files={"file": (filename, self.CSV, "text/csv")},
            data={"description": description},
        )

    def test_nome_de_arquivo_longo_e_encurtado(self, client):
        response = self._upload(client, "x" * 400 + ".csv")
        assert response.status_code == 201
        filename = response.json()["dataset"]["filename"]
        assert len(filename) == 255 and filename.endswith(".csv")

    def test_caractere_nulo_e_removido(self, client):
        dataset = self._upload(client, "base.csv", "ana\x00lise").json()["dataset"]
        assert dataset["description"] == "analise"
        url = f"/datasets/{dataset['id']}"
        assert client.patch(url, json={"description": "no\x00va"}).json()["description"] == "nova"
        comment = client.post(f"{url}/comments", json={"body": "o\x00i"})
        assert comment.json()["body"] == "oi"
        assert client.post(f"{url}/comments", json={"body": "\x00"}).status_code == 422
        preset = client.post(f"{url}/presets", json={"name": "me\x00u"})
        assert preset.json()["name"] == "meu"


def test_migracoes_geram_sql_para_postgresql(monkeypatch, request):
    """Gera o SQL sem conectar; o arquivo fica no cache do pytest para conferência."""
    monkeypatch.setattr(settings, "database_url", "postgresql://u:se%40nha@localhost/db")
    output = io.StringIO()
    config = Config(str(BACKEND / "alembic.ini"), output_buffer=output)
    config.set_main_option("script_location", str(BACKEND / "alembic"))

    command.upgrade(config, "head", sql=True)

    sql = output.getvalue()
    assert "is_active BOOLEAN DEFAULT true NOT NULL" in sql
    assert "CREATE TABLE dataset_comments" in sql
    folder = request.config.cache.mkdir("postgres")
    (folder / "migracoes.sql").write_text(sql, encoding="utf-8")
