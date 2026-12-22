"""Aplica a configuracao do service desk no GLPI, sem duplicar o que ja existe."""

# Constantes do GLPI
TTR, TTO = 0, 1  # SLM::TTR (resolver) e SLM::TTO (atender)
TIPO_CHAMADO = {"incidente": 1, "requisicao": 2}
IGUAL = 0  # condicao "e" dos criterios de regra
AO_CRIAR = 1  # regra roda quando o chamado e criado


class Configurador:
    def __init__(self, api, cfg, log=print):
        self.api = api
        self.cfg = cfg
        self.log = log
        self.criados = 0

    def garantir(self, itemtype, dados, campo="name", listar_como=None):
        """Devolve (id, criado). Procura pelo nome; so cria se nao achar."""
        for item in self.api.listar(listar_como or itemtype):
            if item.get(campo) == dados[campo]:
                self.log(f"  existe  {itemtype}: {dados[campo]}")
                return item["id"], False
        id_ = self.api.criar(itemtype, dados)
        self.criados += 1
        self.log(f"  criado  {itemtype}: {dados[campo]}")
        return id_, True

    def calendario(self):
        c = self.cfg["calendario"]
        id_, novo = self.garantir("Calendar", {"name": c["nome"]})
        if novo:
            for dia in c["dias"]:
                self.api.criar(
                    "CalendarSegment",
                    {
                        "calendars_id": id_,
                        "day": dia,
                        "begin": c["inicio"] + ":00",
                        "end": c["fim"] + ":00",
                    },
                )
        return id_

    def slas(self, calendario_id):
        """Cria o SLM e um SLA de atender e um de resolver por prioridade."""
        nome = self.cfg["slm"]["nome"]
        slm_id, _ = self.garantir(
            "SLM", {"name": nome, "calendars_id": calendario_id, "use_ticket_calendar": 0}
        )
        por_prioridade = {}
        for p in self.cfg["prioridades"]:
            ids = {}
            for chave, tipo, rotulo in (("atender", TTO, "atender"), ("resolver", TTR, "resolver")):
                ids[chave], _ = self.garantir(
                    "SLA",
                    {
                        "name": f"{nome} - {rotulo} - {p['nome']}",
                        "slms_id": slm_id,
                        "type": tipo,
                        "number_time": p[chave],
                        "definition_time": "minute",
                    },
                )
            por_prioridade[p["numero"]] = ids
        return por_prioridade

    def grupos(self):
        return {
            g["nome"]: self.garantir(
                "Group", {"name": g["nome"], "comment": g.get("descricao", ""), "is_assign": 1}
            )[0]
            for g in self.cfg["grupos"]
        }

    def categorias(self, grupos):
        ids = {}
        for c in self.cfg["categorias"]:
            ids[c["nome"]], _ = self.garantir(
                "ITILCategory",
                {
                    "name": c["nome"],
                    "is_incident": int(c["tipo"] in ("incidente", "ambos")),
                    "is_request": int(c["tipo"] in ("requisicao", "ambos")),
                    "is_helpdeskvisible": 1,
                    "groups_id": grupos[c["grupo"]],
                },
            )
        return ids

    def regra(self, nome, criterio, valor, acoes):
        """Regra de negocio de chamados: se criterio == valor, aplica as acoes."""
        id_, novo = self.garantir(
            "RuleTicket",
            {
                "name": nome,
                "match": "AND",
                "is_active": 1,
                "sub_type": "RuleTicket",
                "condition": AO_CRIAR,
                "entities_id": 0,
                "is_recursive": 1,
            },
            listar_como="Rule",  # a busca por RuleTicket da erro na API; Rule lista todas
        )
        if novo:
            self.api.criar(
                "RuleCriteria",
                {"rules_id": id_, "criteria": criterio, "condition": IGUAL, "pattern": valor},
            )
            for campo, v in acoes.items():
                self.api.criar(
                    "RuleAction",
                    {"rules_id": id_, "action_type": "assign", "field": campo, "value": v},
                )

    def regras(self, grupos, categorias, slas):
        for c in self.cfg["categorias"]:
            self.regra(
                f"Atribuicao: {c['nome']} para {c['grupo']}",
                "itilcategories_id",
                categorias[c["nome"]],
                {"_groups_id_assign": grupos[c["grupo"]]},
            )
        for p in self.cfg["prioridades"]:
            ids = slas[p["numero"]]
            self.regra(
                f"SLA: prioridade {p['nome']}",
                "priority",
                p["numero"],
                {"slas_id_tto": ids["atender"], "slas_id_ttr": ids["resolver"]},
            )

    def artigos(self):
        for a in self.cfg.get("artigos", []):
            self.garantir(
                "KnowbaseItem", {"name": a["titulo"], "answer": a["texto"].strip(), "is_faq": 1}
            )

    def chamados(self, categorias):
        for c in self.cfg.get("chamados", []):
            self.garantir(
                "Ticket",
                {
                    "name": c["titulo"],
                    "content": c["descricao"],
                    "type": TIPO_CHAMADO[c["tipo"]],
                    "itilcategories_id": categorias[c["categoria"]],
                    "urgency": c["urgencia"],
                    "impact": c["impacto"],
                },
            )

    def interface(self):
        """Idioma e paleta dos usuarios e colunas da lista de chamados. So muda o que difere."""
        it = self.cfg.get("interface")
        if not it:
            return
        querido = {"language": it["idioma"], "palette": it["paleta"]}
        for u in self.api.listar("User"):
            if u.get("name") in it["usuarios"] and any(u.get(k) != v for k, v in querido.items()):
                self.api.atualizar("User", u["id"], querido)
                self.log(f"  ajustado User: {u['name']} ({it['idioma']}, paleta {it['paleta']})")

        # preferencias globais (users_id 0) de exibicao da busca de chamados
        atuais = sorted(
            (p for p in self.api.listar("DisplayPreference")
             if p.get("itemtype") == "Ticket" and p.get("users_id") == 0),
            key=lambda p: p["rank"],
        )
        if [p["num"] for p in atuais] != it["colunas_chamados"]:
            for p in atuais:
                self.api.apagar("DisplayPreference", p["id"])
            for rank, num in enumerate(it["colunas_chamados"], start=1):
                self.api.criar(
                    "DisplayPreference", {"itemtype": "Ticket", "num": num, "rank": rank, "users_id": 0}
                )
            self.log(f"  ajustado DisplayPreference: colunas de chamados {it['colunas_chamados']}")

    def executar(self):
        calendario = self.calendario()
        slas = self.slas(calendario)
        grupos = self.grupos()
        categorias = self.categorias(grupos)
        self.regras(grupos, categorias, slas)
        self.artigos()
        self.chamados(categorias)
        self.interface()
        self.log(f"Concluido: {self.criados} item(ns) criado(s).")
        return self.criados


def configurar(api, cfg, log=print):
    return Configurador(api, cfg, log).executar()
