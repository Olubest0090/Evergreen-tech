from evergreen.services.recruit_rules import city_role_name, tier_roles

SETTINGS = {"member_role_id": 1, "senior_role_id": 2, "senior_cities": 20}


def test_tier_roles():
    assert tier_roles(19, SETTINGS) == (1, 2)
    assert tier_roles(20, SETTINGS) == (2, 1)
    assert tier_roles(30, {**SETTINGS, "senior_role_id": None}) == (1, None)


def test_city_role_name():
    assert city_role_name(15) == "C11-20"
