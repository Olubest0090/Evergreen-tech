from evergreen.services.dnr_rules import is_protected


def test_members_only_list_leaves_applicants_raidable():
    blocs = {"DNR_MEMBERS"}
    assert is_protected(5, "MEMBER", set(), blocs, {5})
    assert not is_protected(5, "APPLICANT", set(), blocs, {5})


def test_protection_sources():
    assert is_protected(5, "MEMBER", {5}, set(), set())
    assert is_protected(5, "MEMBER", set(), {"ALLIES"}, set())
    assert is_protected(5, "MEMBER", set(), set(), {5})
    assert not is_protected(5, "MEMBER", set(), {"ENEMIES"}, set())
    assert not is_protected(0, "", set(), set(), set())
