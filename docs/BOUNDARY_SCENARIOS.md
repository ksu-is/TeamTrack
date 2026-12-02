# Likely validation and boundary scenarios

## Players
| Field | Invalid / edge values to try | Valid edge values |
|---|---|---|
| Full name | blank, 1 character, 101 characters, `R2D2!!`, `<script>`, only spaces | `Jo`, `D'Souza`, `Anne-Marie O.` |
| Age | blank, 4, 101, 0, -5, `abc`, `12.5`, `1e2`, spaces | 5, 6, 99, 100 |
| Gender | blank, value edited in browser tools to `Robot` | Male, Female, Other |
| Contact | blank, 9 digits, 11 digits, starts with 5, letters | 6xxxxxxxxx - 9xxxxxxxxx, `+91 98765-43210`, `09876543210` |
| Email | blank, `a@b`, `a@@b.com`, spaces, 121+ characters | `a@b.co`, `First.Last+tag@mail.example.in`, upper-case duplicate |
| Sport | blank, value not in the list | each listed sport |
| Date | blank, tomorrow, `2999-01-01`, `31-02-2026`, text | blank (today), today, a past date |
| Search | empty, `%`, `_`, 200 characters, mixed case | partial name, `PLY-0001`, sport name |

## Equipment, cart and checkout
* Quantity: 0, -1, `abc`, `1.5`, blank, 99, 100, exactly the stock, stock + 1, stock = 0.
* Add the same product repeatedly until the stock limit is reached.
* Another browser tab lowers stock between "add to cart" and "place order".
* Cart containing a product the admin has since deleted.
* Total at the free-delivery threshold: subtotal Rs 1999.99 (fee applies) vs Rs 2000.00 (free).
* Tampering: edit hidden fields (`price`, `total`) in the browser; reload the checkout form after submitting; submit with a missing or old checkout token.
* Customer name 100 characters; address 9, 10, 300 and 301 characters.
* Order lookup: wrong case in order number, contact with spaces or +91.

## Admin
* Price: blank, 0, -1, `abc`, `0.001`, `499.999`, 10,00,000 and above.
* Stock: -1, 1.5, blank, 0, 100000, 100001. Duplicate product name differing only by case.
* Image value changed in browser tools to `../../secret.txt`.
* Open admin URLs and POST actions without logging in; use `?next=//evil.example.com` on the login URL.
* Delete a product that appears in an order.
