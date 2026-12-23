# With and without Larder

[← Back to the README](../README.md)

Mixmaker works on its own. If you keep your stock in [Home Assistant Larder](https://github.com/yan14/ha-larder), it can do a few things more:

| | With Larder (7.9+) | Without Larder |
| --- | --- | --- |
| Your stock | read from Larder (area "Genuss / Hobby", public action `larder.get_stock`); you choose which places count | you tick what you own on the *Shelf* tab, or import it from a file |
| Grams | checked against the stock | not checked |
| "Used up" | takes one pack out of Larder (`larder.take`) | takes the tobacco off your shelf |
| "Opened" | marks the pack as opened in Larder (`larder.mark_opened`) | keeps the date in Mixmaker |
| Deduct the grams of a mix | on a confirmed click (`larder.take`, Larder 7.15.1+) | not needed |
| Undo a deduction | yes, up to 30 days (`larder.undo`, Larder 7.16+) | - |
| Changes in the stock | at once (event `larder_stock_changed`, Larder 7.16+), else every 15 minutes | - |
| Opened date, price, weights | read from Larder (7.15.1+) | you enter date, price and pack size yourself |
| Shopping list | Larder keeps its own; "Add to shopping list" uses a to-do list of Home Assistant | "Add to shopping list" uses a to-do list of Home Assistant |
| If Larder does not answer | your own shelf is used | - |

Everything else (mixing, suggestions, grams, heads and pods, my mixes, taste, statistics, sharing) works the same either way. Mixmaker only uses Larder's public actions and never looks into its internals.
