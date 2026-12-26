# Mixing, amounts and costs

[← Back to the README](../../README.md) · 🇬🇧 English · [🇩🇪 Deutsch](../de/mixing.md)

## Mixing

- **Step by step:** choose one tobacco and get suggestions that fit. Add a second one and the suggestions are recalculated for the combination.
- **Mix and match:** choose one tobacco and let the mixer build a mix around it. It is weighted randomness, not "the best hit", so you do not get the same mix every time. Recent mixes are avoided. If nothing really fits your wishes, you get the best compromise, and Mixmaker says so.
- **What do you feel like?** Write a few words in the mixer, for example "fresh with mango" or *dessert without nuts, not too sweet*. Mixmaker shows how it understood them and names the words it does not know. It knows fresh, sweet, sour, fruity, dessert, creamy, spicy, floral, summery, wintry, light, strong and more, and all flavours, in English and German. These are fixed word lists without AI, nothing is sent anywhere. The mood counts until midnight or until "Forget it". *Light* leaves out strong tobacco; when a strength is not entered, it says so.
- **Learns from your sliders:** when you always take less (or more) of a flavour in at least four saved mixes, new mixes start a bit closer to that. The mixer says so, for example *With a little less mint, as you like it*. It only learns from mixes you saved, rated or smoked, not from badly rated ones, and by about a third at most. Under "More → Statistics" you see what was learned, switch it off or let it be forgotten.
- **Classics:** pairs everybody knows, such as grape and mint or raspberry and lemon. A tap fills them with your tobaccos, and you can change everything afterwards. Those that work with your shelf come first; for the others it says which flavour is missing.
- **Hold on to it:** a lock on every tobacco says what stays when you mix again. The base tobacco is locked at first; open it or lock what you like. What you hold on to keeps its share as well. "Completely new mix" keeps nothing.
- **Replace one tobacco:** "Replace" lists similar tobaccos from your shelf and others that go with the rest, each with the match of the whole mix after the change. The share stays the same.
- **Wish for flavours:** "In the mood for" in the mixer takes single flavours, whole families or simply fruit, until midnight. The mixer sees to it that each wish is in the mix if your shelf allows it, and says so if not. The action `generate_mix` knows it as `wanted`.
- **Leave out flavours:** "Not today" in the mixer excludes single flavours or whole families until midnight. What must never be in a mix goes under "More → Guests and dislikes"; that counts for the mix of the day and the action as well. A tobacco you choose yourself may still go in, Mixmaker just mentions it.
- **Never suggest again:** the button below a mix, under "Suggested lately" and after a bad rating makes sure that exactly these tobaccos are not suggested any more, whatever the shares. Or you block only a pair of them, then it is not in bigger mixes either. This counts for mix and match, suggestions, templates, the mix of the day and the action. Saved mixes stay, and you can still mix anything yourself. Under "More → Never suggest again" you take it back.
- **Use it up:** Tick "Use up" next to Mix and match and the mixer prefers tobacco that has been open for long, expires soon or is only enough for one more bowl, and says so. With stock from Larder, tobaccos and mixes show for how many bowls they are good.
- **Wishes and options:** wishes, guests, "Use up", template and places are in one block. On the phone it is folded and says in one line what counts right now.
- **Plan an evening:** "More → Plan an evening" puts together two to eight bowls one after the other, from light to strong for example. Your wishes for today and the guests who are there count. No tobacco is planned more often than the stock allows; if your shelf is not enough for all bowls, it says so. You can replace every bowl on its own, open it in the mixer or put it into the travel bag, and a list tells what the whole evening needs. A tobacco without a strength counts as medium. The plan stays on this device for 18 hours. A mix is only saved when you put it into the travel bag, and nothing is deducted.
- **Recipe templates:** fixed mix patterns like cocktail specs: Sour, Dessert, Long drink and Berry bowl. A template names roles (base, partner, accent, fresh finish) and a taste direction; mix and match fills it from your shelf. Pick one on the Mixer tab or let the mixer choose. Under "More → Recipe templates" you make your own, copy a built-in one, or turn a mix into a template.
- **Sliders:** one slider per tobacco, by finger, mouse or keyboard. The others follow so that the sum stays at 100 %, and the grams change while you move. An exact share can still be typed. The X takes a tobacco out of the mix.
- **Where the score comes from:** a tap on the score shows the points it is made of, and what base, partner, accent and fresh mean.
- **Repeated flavours:** if two tobaccos of a mix bring the same flavour (peach twice, say), the mix card says so, the fit score drops, mix and match avoids it and the shares are a bit smaller for the repeat. Cooling flavours, vanilla and cream may repeat.
- **Mixer view:** "More → Mixer view" switches between the smoke in the colours of the flavours and the bowl seen from above.

## Amounts and costs

- **Grams:** enter how many grams you need and get the amount per tobacco with one decimal place. The sum always matches.
- **Heads and pods:** save profiles with the grams per piece (a bowl, or a pod of about 12 g) and how many pieces you usually use. Two identical pods give a 24 g mix: pick the profile and the count and the grams are filled in. One profile can be the default. Further rounds (a second head, guests) add up, and the amounts per tobacco cover the whole session.
- **Pack data and costs:** per tobacco you can enter the opened date, the price per pack and the grams per pack. Mixmaker shows how long a pack has been open (with a hint after 60 days), the price per gram and the cost of a mix. The shelf shows the price per pack, "Data missing" lists the tobaccos without a price or pack size, and a mix without a cost says which tobacco is to blame; a tap leads there.

## How it works

The flavour knowledge (families, notes, which combinations work) is our own, written for this project. It describes flavours in general terms such as sweet and tart, creamy and fresh, and does not depend on brands. You can correct it. Every suggestion comes with a reason code, which the dashboard turns into text in your language.
