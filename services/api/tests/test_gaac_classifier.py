import pytest

from app.services.gaac_classifier import CLASSIFIER_VERSION, classify, normalize


@pytest.mark.parametrize(
    ("title", "description"),
    [
        ("Comitê de Alocação Global | Dezembro 2099", None),
        ("COMITE DE ALOCACAO GLOBAL - edição fictícia", ""),
        ("GAAC: visão do mês", None),
        ("Update from the Global Asset Allocation Committee", None),
        ("Cenários internacionais", "Presidente do Comitê de Alocação Global apresenta a visão"),
        ("Visão mensal", "Resumo do GAAC de março"),
    ],
)
def test_strong_signals_are_relevant(title: str, description: str | None) -> None:
    result = classify(title, description)
    assert result.status == "relevant"
    assert "Strong GAAC signal" in result.reason
    assert result.version == CLASSIFIER_VERSION
    assert any(s.kind == "strong" for s in result.signals)


def test_reason_says_where_the_signal_was_found() -> None:
    assert "description" in classify("Visão mensal", "Resumo do GAAC").reason
    assert "title" in classify("GAAC", None).reason


def test_acronym_requires_word_boundary() -> None:
    assert classify("GAACX fund launch", None).status == "irrelevant"


@pytest.mark.parametrize(
    "title",
    [
        "🟡 18/12/2099 | ECONOMIA do Brasil e política monetária | Morning Call",
        "ONDE INVESTIR em 2100: CENÁRIO MACRO e OPORTUNIDADES na BOLSA",
        "INVESTIMENTOS GLOBAIS em 2100: onde estão as oportunidades?",
        "Fundos imobiliários estão baratos? | Expert Drops",
    ],
)
def test_generic_macro_and_investment_content_is_irrelevant(title: str) -> None:
    assert classify(title, "Conteúdo genérico sobre mercado e investimentos.").status == "irrelevant"


def test_other_named_committees_are_not_gaac_evidence() -> None:
    copom = classify("COPOM mantém SELIC", "Reunião do Comitê de Política Monetária")
    fomc = classify("FOMC decision", "The Federal Open Market Committee meeting")
    assert copom.status == "irrelevant"
    assert fomc.status == "irrelevant"


def test_global_allocation_context_alone_goes_to_triage() -> None:
    result = classify("Alocação global em 2100: onde investir?", None)
    assert result.status == "uncertain"
    assert "triage" in result.reason


def test_partial_combination_goes_to_triage() -> None:
    assert classify("Reunião do comitê de alocação: visão global", None).status == "uncertain"


def test_consistent_complementary_combination_is_relevant() -> None:
    result = classify("Reunião mensal do comitê", "Alocação global de ativos: edição de março")
    assert result.status == "relevant"
    assert "complementary" in result.reason


def test_configured_committee_member_counts_as_complementary_signal() -> None:
    without = classify("Comitê: alocação global", "Participação especial")
    with_member = classify(
        "Comitê: alocação global", "Com Fulano de Tal", committee_members=["Fulano de Tal"]
    )
    assert without.status == "uncertain"
    assert with_member.status == "relevant"
    assert any(s.name == "committee_member" for s in with_member.signals)


def test_no_signal_is_irrelevant_with_reason() -> None:
    result = classify("Receita de bolo", None)
    assert result.status == "irrelevant"
    assert result.signals == ()
    assert result.reason


def test_normalize_strips_accents_case_and_whitespace() -> None:
    assert normalize("  Comitê   de ALOCAÇÃO\nGlobal ") == "comite de alocacao global"
