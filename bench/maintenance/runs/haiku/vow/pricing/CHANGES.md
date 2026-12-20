# Change requests (apply in order)

1. **Bulk code.** Add code `"BULK"`: 5% off every line whose qty is at least 10, computed per line and
   rounded half up to the cent (so 2.5 cents becomes 3). Lines with qty below 10 get no discount. The valid
   codes are now `""`, `"TEN"` and `"BULK"`.

2. **Discount cap.** A discount can never exceed 5000 cents, and can never exceed the subtotal.

3. **Shipping.** Add 499 cents of shipping when the price after the discount is below 5000 cents; shipping
   is free from 5000 up. An empty cart costs 0 (no shipping).
