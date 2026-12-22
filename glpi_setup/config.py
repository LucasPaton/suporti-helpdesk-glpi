"""Leitura e validacao do arquivo config/servicedesk.toml."""

import tomllib
from pathlib import Path

TIPOS = {"incidente", "requisicao", "ambos"}
PRIORIDADES = {1, 2, 3, 4, 5}


def carregar(caminho):
    with open(Path(caminho), "rb") as f:
        cfg = tomllib.load(f)
    validar(cfg)
    return cfg


def _exigir(item, campos, onde):
    for campo in campos:
        if campo not in item:
            raise ValueError(f"{onde}: falta o campo '{campo}'")


def _nomes(cfg, chave, campo):
    nomes = [i[campo] for i in cfg.get(chave, [])]
    if len(nomes) != len(set(nomes)):
        raise ValueError(f"[[{chave}]]: nomes repetidos")
    return set(nomes)


def validar(cfg):
    """Levanta ValueError com uma mensagem clara se a configuracao estiver errada."""
    _exigir(cfg.get("calendario", {}), ["nome", "dias", "inicio", "fim"], "[calendario]")
    _exigir(cfg.get("slm", {}), ["nome"], "[slm]")
    if not all(0 <= d <= 6 for d in cfg["calendario"]["dias"]):
        raise ValueError("[calendario]: dias devem estar entre 0 e 6")

    for p in cfg.get("prioridades", []):
        _exigir(p, ["numero", "nome", "atender", "resolver"], "[[prioridades]]")
        if p["atender"] <= 0 or p["resolver"] < p["atender"]:
            raise ValueError(f"prioridade {p['nome']}: resolver deve ser >= atender e ambos > 0")
    numeros = {p["numero"] for p in cfg.get("prioridades", [])}
    if numeros != PRIORIDADES or len(cfg["prioridades"]) != len(PRIORIDADES):
        raise ValueError("[[prioridades]]: precisa ter exatamente as prioridades 1 a 5")

    grupos = _nomes(cfg, "grupos", "nome")
    if not grupos:
        raise ValueError("defina ao menos um [[grupos]]")
    for c in cfg.get("categorias", []):
        _exigir(c, ["nome", "tipo", "grupo"], "[[categorias]]")
        if c["tipo"] not in TIPOS:
            raise ValueError(f"categoria {c['nome']}: tipo deve ser um de {sorted(TIPOS)}")
        if c["grupo"] not in grupos:
            raise ValueError(f"categoria {c['nome']}: grupo '{c['grupo']}' nao existe")
    categorias = _nomes(cfg, "categorias", "nome")

    if "interface" in cfg:
        _exigir(cfg["interface"], ["usuarios", "idioma", "paleta", "colunas_chamados"], "[interface]")

    for a in cfg.get("artigos", []):
        _exigir(a, ["titulo", "texto"], "[[artigos]]")
    for ch in cfg.get("chamados", []):
        _exigir(ch, ["titulo", "tipo", "categoria", "urgencia", "impacto", "descricao"], "[[chamados]]")
        if ch["tipo"] not in {"incidente", "requisicao"}:
            raise ValueError(f"chamado {ch['titulo']}: tipo deve ser incidente ou requisicao")
        if ch["categoria"] not in categorias:
            raise ValueError(f"chamado {ch['titulo']}: categoria '{ch['categoria']}' nao existe")
        if not (1 <= ch["urgencia"] <= 5 and 1 <= ch["impacto"] <= 5):
            raise ValueError(f"chamado {ch['titulo']}: urgencia e impacto de 1 a 5")
