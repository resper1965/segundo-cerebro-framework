from pathlib import Path

import yaml

from conftest import KIT, gerar


def test_nucleo_tem_seis_fases_com_ids_unicos():
    fases = yaml.safe_load((KIT / "fases" / "nucleo.yml").read_text(encoding="utf-8"))
    assert [f["numero"] for f in fases] == [0, 1, 2, 3, 4, 5]
    ids = [e["id"] for f in fases for e in f["etapas"]]
    assert len(ids) == len(set(ids))
    for f in fases:
        for e in f["etapas"]:
            assert e["id"].startswith(f"F{f['numero']}.")
            assert e["quem"] in {"consultor", "cliente", "agente"}
            assert {"titulo", "gate", "saida", "pronto_quando"} <= set(e)


def test_brain_check_estrito_na_f26_e_no_painel():
    fases = yaml.safe_load((KIT / "fases" / "nucleo.yml").read_text(encoding="utf-8"))
    etapas = {e["id"]: e for f in fases for e in f["etapas"]}
    assert "--estrito" in etapas["F2.6"]["titulo"] and "--estrito" in etapas["F2.6"]["pronto_quando"]
    assert "--estrito" in etapas["F5.2"]["titulo"]


def test_roteiro_e_status_gerados(tmp_path):
    c = gerar(tmp_path / "c")
    roteiro = (c / "_implantacao" / "roteiro.md").read_text(encoding="utf-8")
    status = (c / "_implantacao" / "status.md").read_text(encoding="utf-8")
    assert "## F0 — Preparação" in roteiro
    assert "## F5 — Entrega" in roteiro
    assert "F3.5" in roteiro
    assert "| F0.1 |" in status and "| pendente |" in status
    ouro = (c / "_implantacao" / "perguntas-ouro.md").read_text(encoding="utf-8")
    assert ouro.count("\n## Pergunta ") == 10


def test_index_linka_implantacao(tmp_path):
    index = (gerar(tmp_path / "c") / "_maps" / "index.md").read_text(encoding="utf-8")
    assert "[[_implantacao/roteiro]]" in index


def test_f05_ativa_hooks_do_pre_commit():
    fases = yaml.safe_load((KIT / "fases" / "nucleo.yml").read_text(encoding="utf-8"))
    f05 = next(e for e in fases[0]["etapas"] if e["id"] == "F0.5")
    assert f05["titulo"] == "Ativar hooks (pre-commit install: gitleaks + brain-check)"
    assert f05["quem"] == "consultor" and f05["gate"] is False


def test_f5_roda_perguntas_ouro_antes_do_aceite():
    fases = yaml.safe_load((KIT / "fases" / "nucleo.yml").read_text(encoding="utf-8"))
    etapas = fases[5]["etapas"]
    ids = [e["id"] for e in etapas]
    ouro = next(i for i, e in enumerate(etapas) if e["titulo"].startswith("Rodar as perguntas-ouro"))
    aceite = next(i for i, e in enumerate(etapas) if e["titulo"] == "Aceite formal do cliente")
    assert ouro == aceite - 1
    e = etapas[ouro]
    assert e["titulo"] == "Rodar as perguntas-ouro (skill perguntas-ouro)"
    assert e["quem"] == "agente" and e["gate"] is True
    assert e["saida"] == "_implantacao/perguntas-ouro.md"
    assert e["pronto_quando"] == "8 ou mais de 10 corretas com fonte"
    assert ids[ouro] in etapas[aceite]["pronto_quando"] and "perguntas-ouro" in etapas[aceite]["pronto_quando"]


def test_roteiro_preserva_ordem_dos_campos_e_traz_etapas_novas(tmp_path):
    c = gerar(tmp_path / "c")
    roteiro = (c / "_implantacao" / "roteiro.md").read_text(encoding="utf-8")
    status = (c / "_implantacao" / "status.md").read_text(encoding="utf-8")
    assert "- id: F0.1\n  titulo:" in roteiro  # ordem do nucleo.yml preservada (sort_keys=False)
    assert "| F0.5 |" in status and "| F5.5 |" in status
    assert "Rodar as perguntas-ouro (skill perguntas-ouro)" in roteiro


def test_readme_ativa_pre_commit_ao_gerar():
    readme = (KIT / "README.md").read_text(encoding="utf-8")
    gerar_sec = readme.split("## Gerar um cérebro", 1)[1].split("\n## ", 1)[0]
    for cmd in ("git init", "pip install pre-commit", "pre-commit install"):
        assert cmd in gerar_sec, cmd
