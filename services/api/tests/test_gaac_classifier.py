import pytest

from app.services.gaac_classifier import CLASSIFIER_VERSION, classify, normalize


@pytest.mark.parametrize(
    ("title", "description"),
    [
        ("Comitê de Alocação Global | Dezembro 2099", None),
        ("COMITE DE ALOCACAO GLOBAL - edição fictícia", ""),
        ("GAAC: visão do mês", None),
        ("Update from the Global Asset Allocation Committee", None),
        # Description-only strong signal corroborated by a specific title signal (1.2).
        ("Alocação global: visão de março", "Resumo do GAAC de março"),
        ("Alocação global: cenários", "Presidente do Comitê de Alocação Global apresenta a visão"),
    ],
)
def test_strong_signals_are_relevant(title: str, description: str | None) -> None:
    result = classify(title, description)
    assert result.status == "relevant"
    assert "Strong GAAC signal" in result.reason
    assert result.version == CLASSIFIER_VERSION
    assert any(s.kind == "strong" for s in result.signals)


def test_reason_says_where_the_signal_was_found() -> None:
    assert "description" in classify("Alocação global", "Resumo do GAAC").reason
    assert "title" in classify("GAAC", None).reason


def test_version_is_1_2() -> None:
    assert CLASSIFIER_VERSION == "gaac-rules-1.2"


@pytest.mark.parametrize(
    ("title", "description"),
    [
        # Incidental mention / citation of the committee inside unrelated content (FICTIONAL).
        (
            "Fundos imobiliários estão baratos? | Expert Drops",
            "Neste episódio fictício falamos de FIIs. Na semana passada o Comitê de Alocação Global "
            "também comentou o tema; confira o vídeo no canal.",
        ),
        (
            "🟡 18/12/2099 | ECONOMIA do Brasil | Morning Call",
            "Destaques do dia (FICTIONAL). Links: playlist do GAAC, Expert Drops, Morning Call.",
        ),
        ("Cenários internacionais", "Presidente do Comitê de Alocação Global apresenta a visão"),
        ("Visão mensal", "Resumo do GAAC de março"),
        # (a) Generic committee/meeting wording in the title does not corroborate (1.2).
        ("Reunião do comitê", "Na semana passada o Comitê de Alocação Global comentou o tema (FICTIONAL)."),
        ("Reunião mensal | Março 2099", "Resumo do GAAC de março"),
        ("Edição especial do comitê", "Playlist do GAAC no canal (FICTIONAL)."),
    ],
)
def test_description_only_strong_mention_goes_to_triage(title: str, description: str) -> None:
    """Regression (Phase 1 review): a committee mention in the description of otherwise unrelated
    content must not be auto-classified as GAAC. Expected result: uncertain, so a human decides."""
    result = classify(title, description)
    assert result.status == "uncertain"
    assert "only in description" in result.reason
    assert "triage" in result.reason
    assert any(s.kind == "strong" and s.field == "description" for s in result.signals)


def test_title_strong_signal_is_relevant_even_with_unrelated_description() -> None:
    result = classify("Comitê de Alocação Global | Dezembro 2099", "Inscreva-se no canal (FICTIONAL)")
    assert result.status == "relevant"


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


@pytest.mark.parametrize(
    ("title", "members"),
    [
        ("Alocação global: visão de dezembro (FICTIONAL)", ()),
        ("Com Fulana de Tal (FICTIONAL)", ("Fulana de Tal",)),
    ],
)
def test_specific_title_signal_corroborates_description_strong_signal(
    title: str, members: tuple[str, ...]
) -> None:
    """(b) A specific title signal (global-allocation context or configured participant)
    corroborates a strong signal in the description: relevant, per the documented rule."""
    result = classify(title, "Resumo do Comitê de Alocação Global (FICTIONAL).", committee_members=members)
    assert result.status == "relevant"
    assert "Strong GAAC signal" in result.reason


@pytest.mark.parametrize(
    "title",
    [
        "GAAC | Dezembro 2099",
        "Comitê de Alocação Global | Dezembro 2099",
        "Global Asset Allocation Committee",
    ],
)
def test_strong_title_signal_is_relevant(title: str) -> None:
    """(c) A strong signal in the title is relevant on its own."""
    assert classify(title, None).status == "relevant"
