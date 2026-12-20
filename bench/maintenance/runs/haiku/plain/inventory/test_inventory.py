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


def test_restock_existing_sku():
    assert restock(STOCK, "a", 3) == [Item("a", 8, 1), Item("b", 2, 2)]


def test_restock_new_sku_appended():
    assert restock(STOCK, "z", 4) == [Item("a", 5, 1), Item("b", 2, 2), Item("z", 4, 0)]


def test_restock_amount_error():
    assert restock(STOCK, "a", 0) == "err:amount"
    assert restock(STOCK, "z", -1) == "err:amount"


def test_reserve_many_applies_in_order():
    reqs = [Req("a", 2), Req("a", 1)]
    assert reserve_many(STOCK, reqs) == [Item("a", 5, 4), Item("b", 2, 2)]


def test_reserve_many_empty_returns_unchanged():
    assert reserve_many(STOCK, []) == STOCK


def test_reserve_many_all_or_nothing():
    # second request fails (only 4 unreserved on "a" after the first); first error returned
    reqs = [Req("a", 3), Req("a", 2)]
    assert reserve_many(STOCK, reqs) == "err:stock"
    # the input list is not modified
    assert STOCK == [Item("a", 5, 1), Item("b", 2, 2)]


def test_reserve_many_returns_first_error():
    assert reserve_many(STOCK, [Req("z", 1), Req("a", 0)]) == "err:sku"
    assert reserve_many(STOCK, [Req("a", 1), Req("b", 1)]) == "err:stock"


def test_low_stock_sorted_by_available():
    # available: a=4, b=0, c=2, d=10
    items = [Item("d", 10, 0), Item("b", 2, 2), Item("a", 5, 1), Item("c", 4, 2)]
    assert low_stock(items, 3) == ["b", "c"]
    assert low_stock(items, 5) == ["a", "b", "c"]
    assert low_stock(items, 0) == []


def test_low_stock_empty():
    assert low_stock([], 1) == []
