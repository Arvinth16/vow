from inventory import Item, Req, low_stock, release, reserve, reserve_many, restock, ship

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


def test_restock():
    assert restock(STOCK, "a", 3) == [Item("a", 8, 1), Item("b", 2, 2)]
    assert restock(STOCK, "z", 4) == [Item("a", 5, 1), Item("b", 2, 2), Item("z", 4, 0)]
    assert restock(STOCK, "a", 0) == "err:amount"
    assert restock(STOCK, "z", -1) == "err:amount"


def test_reserve_many():
    assert reserve_many(STOCK, [Req("a", 2), Req("b", 0)]) == "err:amount"
    assert reserve_many(STOCK, [Req("a", 2), Req("a", 2)]) == [Item("a", 5, 5), Item("b", 2, 2)]
    assert reserve_many(STOCK, []) == STOCK
    # all or nothing: the first failing request is reported and nothing is reserved
    assert reserve_many(STOCK, [Req("a", 1), Req("b", 1)]) == "err:stock"
    assert reserve_many(STOCK, [Req("a", 1), Req("z", 1)]) == "err:sku"
    assert STOCK == [Item("a", 5, 1), Item("b", 2, 2)]


def test_low_stock():
    assert low_stock(STOCK, 1) == ["b"]
    assert low_stock(STOCK, 5) == ["a", "b"]
    assert low_stock(STOCK, 0) == []
    assert low_stock([Item("z", 3, 0), Item("m", 9, 0), Item("a", 1, 0)], 2) == ["a"]
