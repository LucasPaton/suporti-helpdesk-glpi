"""Cliente minimo da API REST do GLPI (so biblioteca padrao)."""

import base64
import json
import urllib.error
import urllib.request


class ErroAPI(Exception):
    pass


class ClienteGLPI:
    def __init__(self, url, usuario, senha, app_token=""):
        self.url = url.rstrip("/")
        self.usuario = usuario
        self.senha = senha
        self.app_token = app_token
        self.sessao = None

    def _requisicao(self, metodo, caminho, corpo=None, cabecalhos=None):
        cab = {"Content-Type": "application/json", **(cabecalhos or {})}
        if self.app_token:
            cab["App-Token"] = self.app_token
        if self.sessao:
            cab["Session-Token"] = self.sessao
        dados = json.dumps(corpo).encode() if corpo is not None else None
        req = urllib.request.Request(f"{self.url}/{caminho}", data=dados, headers=cab, method=metodo)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                texto = resp.read().decode()
        except urllib.error.HTTPError as e:
            texto = e.read().decode()
            if "ERROR_RANGE_EXCEED_TOTAL" in texto:  # tabela vazia
                return []
            raise ErroAPI(f"{metodo} {caminho} -> {e.code}: {texto}") from e
        return json.loads(texto) if texto else None

    def iniciar_sessao(self):
        auth = base64.b64encode(f"{self.usuario}:{self.senha}".encode()).decode()
        resp = self._requisicao("GET", "initSession", cabecalhos={"Authorization": f"Basic {auth}"})
        self.sessao = resp["session_token"]

    def listar(self, itemtype):
        return self._requisicao("GET", f"{itemtype}?range=0-9999&is_deleted=0") or []

    def obter(self, itemtype, id_, sub=""):
        return self._requisicao("GET", f"{itemtype}/{id_}" + (f"/{sub}" if sub else ""))

    def criar(self, itemtype, dados):
        """Cria um item e devolve o id."""
        return self._requisicao("POST", itemtype, {"input": dados})["id"]

    def atualizar(self, itemtype, id_, dados):
        self._requisicao("PUT", f"{itemtype}/{id_}", {"input": dados})

    def apagar(self, itemtype, id_):
        """Apaga de vez (sem passar pela lixeira)."""
        self._requisicao("DELETE", f"{itemtype}/{id_}?force_purge=true")
