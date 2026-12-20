from inventory import Item, release, reserve, ship

STOCK = [Item("a", 5, 1), Item("b", 2, 2)]


def test_reserve_release_ship():
    assert reserve(STOCK, "a", 4) == [Item("a", 5, 5), Item("b", 2, 2)]
    assert release(STOCK, "b", 2) == [Item("a", 5, 1), Item("b", 2, 0)]
    assert ship(STOCK, "b", 1) == [Item("a", 5, 1), Item("b", 1, 1)]


def test_errors():
    assert reserve(STOCK, "a", 0) == "err:amount"
    assert reserve(STOCK, "z", 1) == "err:sku"
    assert reserve(STOCK, "a", 5) == "err:stock"
    assert release(STOCK, "a", 2) == "err:reserved"
    assert ship(STOCK, "a", 2) == "err:reserved"
