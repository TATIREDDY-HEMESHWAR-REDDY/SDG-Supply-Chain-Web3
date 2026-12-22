import pytest

from sdg.chain import ChainError, SupplyChain


@pytest.fixture
def chain():
    return SupplyChain.deploy()


def add(chain, actor="manufacturer"):
    return chain.add_product(actor, "Cotton bales", "Coimbatore", "Mumbai", 1_134_000)


def test_manufacturer_can_add_and_history_starts(chain):
    p = add(chain)
    assert p["id"] == 1 and p["status"] == "Manufactured" and p["carbon_kg"] == 1134
    assert [h["status"] for h in chain.history(1)] == ["Manufactured"]


@pytest.mark.parametrize("actor", ["transporter", "retailer", "admin"])
def test_only_manufacturers_can_add(chain, actor):
    with pytest.raises(ChainError, match="role"):
        add(chain, actor)


def test_full_lifecycle_with_correct_roles(chain):
    add(chain)
    assert chain.advance("transporter", 1)["status"] == "InTransit"
    assert chain.advance("transporter", 1)["status"] == "Delivered"
    assert chain.advance("retailer", 1)["status"] == "Received"
    assert [(h["status"], h["by"]) for h in chain.history(1)] == [
        ("Manufactured", "manufacturer"),
        ("InTransit", "transporter"),
        ("Delivered", "transporter"),
        ("Received", "retailer"),
    ]


def test_wrong_role_cannot_move_a_shipment(chain):
    add(chain)
    with pytest.raises(ChainError, match="role"):
        chain.advance("retailer", 1)  # retailer can't mark it in transit
    with pytest.raises(ChainError, match="role"):
        chain.advance("manufacturer", 1)
    chain.advance("transporter", 1)
    chain.advance("transporter", 1)
    with pytest.raises(ChainError, match="role"):
        chain.advance("transporter", 1)  # only the retailer confirms receipt


def test_received_is_final(chain):
    add(chain)
    for actor in ("transporter", "transporter", "retailer"):
        chain.advance(actor, 1)
    with pytest.raises(ChainError, match="already been received"):
        chain.advance("retailer", 1)


def test_unknown_product_and_empty_fields(chain):
    with pytest.raises(ChainError, match="not found"):
        chain.get_product(99)
    with pytest.raises(ChainError, match="required"):
        chain.add_product("manufacturer", "", "A", "B", 1)


def test_only_admin_can_grant_roles(chain):
    fn = chain.contract.functions.grantRole(chain.accounts["retailer"], 1)
    with pytest.raises(ChainError, match="admin"):
        chain._send("transporter", fn)


def test_events_are_emitted(chain):
    add(chain)
    chain.advance("transporter", 1)
    logs = chain.contract.events.StatusChanged().get_logs(from_block=0)
    assert len(logs) == 1 and logs[0].args.id == 1 and logs[0].args.status == 1
