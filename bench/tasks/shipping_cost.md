# shipping_cost

`shipping_cost(weight_grams: int, express: bool) -> int`

Return a parcel's shipping price in cents.

- Inputs: `weight_grams >= 1`.
- Up to and including 500 g: 499.
- Over 500 g up to and including 2000 g: 499 plus 150 for each started 250 g above 500 g (so 501 g to 750 g add 150, 751 g to 1000 g add 300, and so on).
- Over 2000 g: 1399 plus 100 for each started 1000 g above 2000 g.
- Express: double the price, then add 300.
- The final price, standard or express, is capped at 9999.

Examples: `shipping_cost(500, False) == 499`, `shipping_cost(501, False) == 649`, `shipping_cost(2001, False) == 1499`, `shipping_cost(3000, True) == 3298`.
