import pytest

from roles import DEFAULT_ROLES, match, normalize


@pytest.mark.parametrize('term', DEFAULT_ROLES.split(','))
def test_legacy_default_matches_each_stock_term(term):
    labels, reasons, unknown = match(normalize(term + ' specialist'), '', {'roles': DEFAULT_ROLES})
    assert labels and not reasons and not unknown


def test_custom_terms_and_categories_are_alternatives():
    profile = {'categories': 'support', 'roles': 'Contabilidade'}
    assert match('analista de contabilidade', '', profile)[0] == ['contabilidade']
    assert match('tecnico de suporte', '', profile)[0] == ['Suporte técnico']
    assert match('arquiteto', '', profile)[1] == ['Cargo fora do filtro']
    assert match('arquiteto', '', {'categories': 'all', 'roles': ''}) == ([], [], [])


def test_contract_and_experience_use_title_and_explicit_metadata():
    profile = {'categories': 'support', 'seniority': 'junior', 'contracts': 'clt'}
    result = match('analista de suporte jr.', 'regime de contratacao: clt', profile)
    assert result == (['Suporte técnico'], [], [])
    _, reasons, unknown = match('analista de suporte', 'work alongside senior staff', profile)
    assert not reasons and len(unknown) == 2
    _, reasons, unknown = match('analista de suporte senior', 'contract type: temporary', profile)
    assert len(reasons) == 2 and not unknown


def test_multiple_detected_options_require_review_when_some_do_not_match():
    _, reasons, unknown = match('developer', 'contract type: temporary / permanent', {'contracts': 'permanent'})
    assert not reasons and unknown == ['Confirmar opções de tipo de contrato']
