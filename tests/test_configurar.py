import copy
from pathlib import Path

import pytest

from glpi_setup.config import carregar, validar
from glpi_setup.configurar import TTO, TTR, configurar

CONFIG = Path(__file__).parent.parent / "config" / "servicedesk.toml"


class GLPIFalso:
    """API em memoria com a mesma interface do ClienteGLPI (listar/criar/atualizar/apagar)."""

    def __init__(self):
        self.tabelas = {}
        self.chamadas = []

    def listar(self, itemtype):
        itemtype = "RuleTicket" if itemtype == "Rule" else itemtype  # Rule lista todas as regras
        return list(self.tabelas.get(itemtype, []))

    def criar(self, itemtype, dados):
        tabela = self.tabelas.setdefault(itemtype, [])
        id_ = len(tabela) + 1
        tabela.append({"id": id_, **dados})
        self.chamadas.append((itemtype, dados))
        return id_

    def atualizar(self, itemtype, id_, dados):
        next(i for i in self.tabelas[itemtype] if i["id"] == id_).update(dados)
        self.chamadas.append((itemtype, dados))

    def apagar(self, itemtype, id_):
        self.tabelas[itemtype] = [i for i in self.tabelas[itemtype] if i["id"] != id_]


@pytest.fixture
def cfg():
    return carregar(CONFIG)


def test_config_do_projeto_e_valida(cfg):
    assert len(cfg["categorias"]) >= 5
    assert {g["nome"][:2] for g in cfg["grupos"]} == {"N1", "N2"}


def test_categoria_com_grupo_inexistente_e_rejeitada(cfg):
    ruim = copy.deepcopy(cfg)
    ruim["categorias"][0]["grupo"] = "N9"
    with pytest.raises(ValueError, match="N9"):
        validar(ruim)


def test_faltando_prioridade_e_rejeitado(cfg):
    ruim = copy.deepcopy(cfg)
    ruim["prioridades"].pop()
    with pytest.raises(ValueError, match="1 a 5"):
        validar(ruim)


def test_resolver_menor_que_atender_e_rejeitado(cfg):
    ruim = copy.deepcopy(cfg)
    ruim["prioridades"][0]["resolver"] = 1
    with pytest.raises(ValueError, match="resolver"):
        validar(ruim)


def test_primeira_execucao_cria_tudo(cfg):
    api = GLPIFalso()
    criados = configurar(api, cfg, log=lambda _: None)
    t = api.tabelas
    assert criados > 0
    assert len(t["ITILCategory"]) == len(cfg["categorias"])
    assert len(t["Group"]) == 2
    assert len(t["SLA"]) == 2 * len(cfg["prioridades"])
    assert len(t["KnowbaseItem"]) == len(cfg["artigos"])
    assert len(t["Ticket"]) == len(cfg["chamados"])
    assert len(t["CalendarSegment"]) == 5


def test_segunda_execucao_nao_duplica(cfg):
    api = GLPIFalso()
    configurar(api, cfg, log=lambda _: None)
    antes = {k: len(v) for k, v in api.tabelas.items()}
    assert configurar(api, cfg, log=lambda _: None) == 0
    assert {k: len(v) for k, v in api.tabelas.items()} == antes


def test_montagem_das_chamadas(cfg):
    api = GLPIFalso()
    configurar(api, cfg, log=lambda _: None)
    t = api.tabelas

    # SLA de prioridade muito alta: 15 min para atender e 240 para resolver
    por_nome = {s["name"]: s for s in t["SLA"]}
    tto = por_nome["SLA Service Desk - atender - Muito alta"]
    ttr = por_nome["SLA Service Desk - resolver - Muito alta"]
    assert (tto["type"], tto["number_time"]) == (TTO, 15)
    assert (ttr["type"], ttr["number_time"]) == (TTR, 240)

    # categoria de rede vai para o N2 e so aceita incidente
    rede = next(c for c in t["ITILCategory"] if c["name"] == "Rede e internet")
    n2 = next(g for g in t["Group"] if g["name"].startswith("N2"))
    assert rede["groups_id"] == n2["id"]
    assert (rede["is_incident"], rede["is_request"]) == (1, 0)

    # cada regra tem um criterio e as acoes ligadas a ela
    regra_sla = next(r for r in t["RuleTicket"] if r["name"] == "SLA: prioridade Alta")
    criterio = next(c for c in t["RuleCriteria"] if c["rules_id"] == regra_sla["id"])
    assert (criterio["criteria"], criterio["pattern"]) == ("priority", 4)
    campos = {a["field"] for a in t["RuleAction"] if a["rules_id"] == regra_sla["id"]}
    assert campos == {"slas_id_tto", "slas_id_ttr"}


def test_interface_em_portugues_e_colunas_dos_chamados(cfg):
    api = GLPIFalso()
    api.tabelas["User"] = [
        {"id": 2, "name": "glpi", "language": "en_GB", "palette": "auror"},
        {"id": 9, "name": "outro", "language": "en_GB", "palette": "auror"},
    ]
    api.tabelas["DisplayPreference"] = [
        {"id": 1, "itemtype": "Ticket", "num": 4, "rank": 1, "users_id": 0},
        {"id": 2, "itemtype": "Computer", "num": 4, "rank": 1, "users_id": 0},
    ]
    configurar(api, cfg, log=lambda _: None)
    usuarios = {u["name"]: u for u in api.tabelas["User"]}
    assert (usuarios["glpi"]["language"], usuarios["glpi"]["palette"]) == ("pt_BR", "suporti")
    assert usuarios["outro"]["language"] == "en_GB"  # fora da lista: nao mexe
    colunas = sorted(
        (p for p in api.tabelas["DisplayPreference"] if p["itemtype"] == "Ticket"), key=lambda p: p["rank"]
    )
    assert [p["num"] for p in colunas] == cfg["interface"]["colunas_chamados"]
    assert any(p["itemtype"] == "Computer" for p in api.tabelas["DisplayPreference"])

    antes = len(api.chamadas)
    configurar(api, cfg, log=lambda _: None)
    novas = [c for c in api.chamadas[antes:] if c[0] in ("User", "DisplayPreference")]
    assert novas == []  # segunda execucao nao muda nada
