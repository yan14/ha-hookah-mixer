# With and without Larder

[← Back to the README](../../README.md) · 🇬🇧 English · [🇩🇪 Deutsch](../de/larder.md)

Mixmaker works on its own. If you keep your stock in [Home Assistant Larder](https://github.com/yan14/ha-larder), it can do a few things more:

| | With Larder (7.9+) | Without Larder |
| --- | --- | --- |
| Your stock | read from Larder (area "Genuss / Hobby", public action `larder.get_stock`); you choose which places count | you tick what you own on the *Shelf* tab, or import it from a file; if you like, with [packs and grams](shelf.md#own-packs-without-larder) |
| Grams | checked against the stock | checked against your own packs, if you entered any |
| "Used up" | takes one pack out of Larder (`larder.take`) | takes the open pack out of your list, or the tobacco off your shelf |
| "Opened" | marks the pack as opened in Larder (`larder.mark_opened`) | keeps the date in Mixmaker |
| Deduct the grams of a mix | on a confirmed click (`larder.take`, Larder 7.15.1+) | on a confirmed click, from your own packs |
| Undo a deduction | yes, up to 30 days (`larder.undo`, Larder 7.16+) | yes, up to 30 days |
| Changes in the stock | at once (event `larder_stock_changed`, Larder 7.16+), else every 15 minutes | - |
| Opened date, price, weights | read from Larder (7.15.1+) | you enter date, price and pack size yourself |
| Barcodes | those of your packs and Larder's own list (`larder.get_barcodes`, Larder 7.31+), after a preview | from a file or typed in |
| Shopping list | Larder keeps its own; "To the shopping list" uses a to-do list of Home Assistant | "To the shopping list" uses a to-do list of Home Assistant |
| Best-before dates, shops, receipts, minimum stock | yes | no, that stays with Larder |
| If Larder does not answer | your own shelf is used | - |

Everything else (mixing, suggestions, grams, heads and pods, my mixes, taste, statistics, sharing) works the same either way. Mixmaker only uses Larder's public actions and never looks into its internals.

**Only one of the two counts.** While the stock comes from Larder, your own packs rest: they stay saved, are never added to it, and the "Shelf source" says how many there are. Without Larder they count again. If Larder is installed but does not answer for a moment, only the ticks on your own shelf count, not the old grams.

You need Larder 7.9 or newer (action `larder.get_stock`). Larder 7.15.1 adds opened date, prices, weights and the gram deduction, 7.16 undo, live changes, barcodes and pictures.

## What Larder adds, in detail

- **Costs and real consumption (Larder 7.16):** What a mix costs in total and per bowl, the last price per shop and the price history of a tobacco. The statistics show what was really smoked: grams and costs per month, most smoked tobaccos and mixes.
- **Running low:** The minimum stock of a product in Larder counts as almost empty, else your own limit, and you see for about how many days a tobacco lasts.
- **Deduct what you mixed:** "Mixed" takes the grams out of your stock after you confirm, tells you per tobacco what was taken, and takes amount and cost along into the diary later. "Smoked" does both at once. "Only deduct" under "More for this mix" leaves the diary out. Needs Larder 7.15.1. With Larder 7.16 you can undo it, also when you discard the mix, choose "Only if there is enough" (all or nothing), and find the name of the mix in Larder's history.
- **Move into a tin (Larder 7.40):** at the tobacco on the shelf you move part of a pack into a tin of Larder, for the travel bag for example. After you confirm there is less in the pack and more in the tin; the total stays the same and nothing counts as smoked. It can be undone. For mixing Mixmaker takes the opened pack first. If it shall come from the tin, choose only its place under "Shelf source". Tins and their NFC tags are set up in Larder.
- **One session, one entry:** if you wrote the session into the diary within the last six hours, with the timer for example, the deduction is added to that entry. The mix counts once.
- **Packs at a glance:** with Larder the editor lists every pack with weights, fill level, opened, put-away and best-before (or use-by) date, price and picture; tobaccos that run low are marked.
- **Your shelf:** by default only tobacco you actually have is suggested. Without Larder you tick the shelf yourself. With [Larder 7.9+](https://github.com/yan14/ha-larder) the stock is read through its public action `larder.get_stock` (area "Genuss / Hobby"): a tobacco counts as available when it is on stock, the grams are checked against the mix, and you can pick which Larder places count: an area or one compartment of it (e.g. only "Travel bag" today, only "Cellar shelf 1" tomorrow). For a compartment its packs are added up exactly (Larder 7.13+; older versions only give an upper limit). Larder products the dataset does not know show up without flavours, so you can add them. On its own Larder is only read; packs are taken out or opened only when you confirm it with a click. If Larder is missing or does not answer, your own shelf is used.
- **Names in the history:** Larder's history only holds the name of a pack. Mixmaker therefore remembers which tobacco that was, even when the pack is gone. If a name stays unclear, pick the right one under "Which tobacco is this?" in the statistics or the year in review.
- **Used up:** a button on the shelf takes one pack out of Larder through its public action `larder.take` (with confirmation). Whether the tobacco then goes on the shopping list is set in Larder, per product. Without Larder it simply takes the tobacco off your shelf.
- **Shopping list:** One tap puts a tobacco on the shopping list, after asking. Larder 7.17 chooses the list, otherwise you pick a to-do list of Home Assistant.
