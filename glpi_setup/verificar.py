"""Confere pela API se a configuracao existe e se um chamado novo recebe categoria, grupo e SLA."""

import time

from .configurar import TIPO_CHAMADO


def _nomes(api, itemtype):
    return {i["name"] for i in api.listar(itemtype)}


def verificar(api, cfg, log=print):
    """Devolve a lista de falhas (vazia = tudo certo)."""
    falhas = []

    def conferir(itemtype, esperados):
        faltam = set(esperados) - _nomes(api, itemtype)
        log(f"  {itemtype}: {'OK' if not faltam else 'FALTAM ' + str(sorted(faltam))}")
        falhas.extend(f"{itemtype} ausente: {n}" for n in sorted(faltam))

    conferir("ITILCategory", [c["nome"] for c in cfg["categorias"]])
    conferir("Group", [g["nome"] for g in cfg["grupos"]])
    nome_slm = cfg["slm"]["nome"]
    conferir("SLM", [nome_slm])
    conferir(
        "SLA",
        [f"{nome_slm} - {r} - {p['nome']}" for p in cfg["prioridades"] for r in ("atender", "resolver")],
    )
    conferir("KnowbaseItem", [a["titulo"] for a in cfg["artigos"]])

    # abre um chamado e confere o que as regras aplicaram
    categoria = cfg["categorias"][0]
    cat_id = next(i["id"] for i in api.listar("ITILCategory") if i["name"] == categoria["nome"])
    grupo_id = next(i["id"] for i in api.listar("Group") if i["name"] == categoria["grupo"])
    novo = api.criar(
        "Ticket",
        {
            "name": f"Teste automatico {int(time.time())}",
            "content": "Chamado aberto pelo teste de ponta a ponta.",
            "type": TIPO_CHAMADO["incidente"],
            "itilcategories_id": cat_id,
            "urgency": 4,
            "impact": 4,
        },
    )
    chamado = api.obter("Ticket", novo)
    prioridade = next(p for p in cfg["prioridades"] if p["numero"] == chamado["priority"])
    sla_ttr = next(
        (s for s in api.listar("SLA") if s["id"] == chamado["slas_id_ttr"]), {"name": None}
    )
    esperado = f"{nome_slm} - resolver - {prioridade['nome']}"
    grupos_do_chamado = [g["groups_id"] for g in api.obter("Ticket", novo, "Group_Ticket")]

    log(f"  chamado #{novo}: prioridade={prioridade['nome']}, SLA resolver={sla_ttr['name']}")
    if chamado["itilcategories_id"] != cat_id:
        falhas.append("categoria do chamado nao foi gravada")
    if sla_ttr["name"] != esperado:
        falhas.append(f"SLA aplicado '{sla_ttr['name']}', esperado '{esperado}'")
    if grupo_id not in grupos_do_chamado:
        falhas.append("grupo da categoria nao foi atribuido ao chamado")
    api.apagar("Ticket", novo)  # o chamado de teste nao fica na lista de exemplo
    return falhas
