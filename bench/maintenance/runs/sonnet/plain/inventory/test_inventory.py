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


from inventory import Req, low_stock, reserve_many, restock


def test_restock():
    assert restock(STOCK, "a", 3) == [Item("a", 8, 1), Item("b", 2, 2)]
    assert restock(STOCK, "z", 3) == [Item("a", 5, 1), Item("b", 2, 2), Item("z", 3, 0)]
    assert restock(STOCK, "a", 0) == "err:amount"
    assert restock(STOCK, "z", -1) == "err:amount"
    assert STOCK == [Item("a", 5, 1), Item("b", 2, 2)]


def test_reserve_many():
    assert reserve_many(STOCK, []) == STOCK
    assert reserve_many(STOCK, [Req("a", 2), Req("a", 2)]) == [Item("a", 5, 5), Item("b", 2, 2)]
    assert reserve_many(STOCK, [Req("a", 2), Req("a", 3)]) == "err:stock"
    assert reserve_many(STOCK, [Req("a", 1), Req("z", 1), Req("b", 1)]) == "err:sku"
    assert reserve_many(STOCK, [Req("a", 1), Req("b", 0), Req("z", 1)]) == "err:amount"
    assert STOCK == [Item("a", 5, 1), Item("b", 2, 2)]


def test_low_stock():
    items = [Item("c", 5, 0), Item("b", 2, 2), Item("a", 3, 1)]
    assert low_stock(items, 3) == ["a", "b"]
    assert low_stock(items, 2) == ["b"]
    assert low_stock(items, 0) == []
    assert low_stock([], 5) == []
