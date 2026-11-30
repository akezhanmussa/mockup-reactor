# Prompts and commands: draft

> **Nothing here runs without the Commander's approval.** Gates: brandkit call → each batch (shot list + `generate cost` total) → any reroll.
> product-photoshoot's backend writes the final model prompt. We pass only a **short intent**, never a hand-written full prompt.

## ⚠️ Known issue: nsfw false positives (found 2026-11-30)
- With the full `product-photoshoot create` flow, about 4 of 5 jobs came back `status "nsfw"`. That included plain items like a table lamp, and logo-only reference images. Failed jobs are refunded.
- `gpt_image_2` on its own renders the same subjects fine. The likely trigger is the enhancer's `[STYLE REFERENCE]` section, which names fashion photographers.
- **Workaround:** `scripts/gen2.sh` runs the enhancer with `--enhance-only`, strips `[STYLE REFERENCE]`, then renders through `higgsfield generate create gpt_image_2` with the same references. The enhancer still writes the prompt; we only remove one section.
- Raster logo references (`logo-on-*.png`) also tripped the filter. For now the wordmark is described in text: "HOFMANN wordmark in extra-wide heavy extended sans-serif capitals".

## Step 0: brand prep (one time)
```sh
# rasterize logos for use as reference images (SVG not accepted as image ref)
# done via qlmanage (macOS): logo-on-dark.png / logo-on-light.png, 2000x2000, wordmark centred
```
Gate 1: **one** `higgsfield-brandkit` call to lock the palette, wordmark and master gift box as a reusable reference. The output goes to `brand/hofmann/kit/`, including `master-box.png`.

## Shot templates
```sh
# Shot 1: product (defines the item)
higgsfield product-photoshoot create --mode product_shot \
  --prompt "<PRODUCT INTENT>, <STYLE>" \
  --image brand/hofmann/logo-on-dark.png --count 1

# Shot 2: hero
higgsfield product-photoshoot create --mode <lifestyle_scene|conceptual_product> \
  --prompt "<HERO INTENT>, <STYLE>" \
  --image out/<n>/product.png --count 1

# Shot 3: gift box
higgsfield product-photoshoot create --mode lifestyle_scene \
  --prompt "<item> nestled in a graphite gift box with gold foil HOFMANN lid, greeting card 'С Новым годом! / Жаңа жылыңыз құтты болсын!', unboxing from above, <STYLE>" \
  --image out/<n>/product.png --image brand/hofmann/kit/master-box.png --count 1
```

**Style suffixes**
- **A:** `dark luxe, graphite and gold, moody winter interior, warm tungsten light`
- **B:** `scandinavian winter, light oak and soft grey, airy daylight, linen and pine`
- **C:** `kazakh festive, subtle gold oyu-ornek ornament accents, felt and dastarkhan, graphite and gold`

## Intents per concept
| # | Product intent (shot 1) | Hero intent (shot 2) |
|---|---|---|
| 1 | graphite hand coffee grinder with gold engraved HOFMANN wordmark, two double-wall glass cups, gold spoon, fitted tray | coffee kit on dark stone kitchen island at night, steam, snow behind window |
| 2 | graphite linen apron with gold embroidered HOFMANN on pocket, matching quilted oven mitt | apron hanging in light oak kitchen beside built-in oven, gingerbread cooling on tray |
| 3 | knitted graphite and cream throw blanket with oyu-ornek jacquard border, gold woven HOFMANN corner label | throw draped over felt seat beside a dastarkhan with tea, warm lamplight |
| 4 | cordless mushroom table lamp, matte graphite, gold base ring, engraved HOFMANN, warm glow | lamp glowing on designer's desk with kitchen plans and material samples, winter evening |
| 5 | light grey stainless travel tumbler, LED temperature display in lid, graphite HOFMANN print | tumbler in gloved hand at snowy construction site of bright new apartment block, lid shows 62° |
| 6 | glass snow globe on graphite base with gold HOFMANN, miniature kitchen inside with built-in oven, hood, hob and small dastarkhan, gold flakes | snow globe levitating in dark space, gold oyu-ornek light patterns, flakes mid-swirl |
| 7 | four graphite enamel christmas ornaments shaped as oven, range hood, coffee machine, washing machine, gold details and loops, presentation tray | ornaments floating against deep graphite, bokeh tree lights, gold reflections |
| 8 | frosted glass reed diffuser, graphite cap, gold foil label «Ценность комфорта», three scent variants | diffuser on light oak shelf beside scandinavian kitchen, pine sprig, morning light |

## Credit plan
- 3 shots × N picked concepts. Before each batch, run `higgsfield generate cost` (or the equivalent cost check) and show the total.
- First-pass cap: **about 300 credits**. Max 2 rerolls per shot, each one approved.
- Outputs go to `out/<concept-number>/{product,hero,box}.png`.
