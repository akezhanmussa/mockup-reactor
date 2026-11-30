# Pivot: brick-set gifts (senior feedback, 2026-11-30)

## Feedback → decisions
| # | Senior feedback | Decision |
|---|---|---|
| 1 | Batch 1 "looks like shit", especially the mushroom lamp | Batch 1 is shelved and the lamp is dropped. Ideas 1–8 are replaced. |
| 2 | Pick up LEGO for the mockups | The merch becomes **3–4 custom brick-set gifts**. They are LEGO-*compatible* sets made in China. Never use the LEGO name or logo on the merch, because it's a trademark. |
| 3 | Use Nano Banana Pro | Render on `nano_banana_pro`, 2k, at **2 credits per image** |
| 4 | Prompts based on Higgsfield skills | Prompts come from the **product-photoshoot skill's enhancer** (`--enhance-only`), never freehand, then render on Nano Banana Pro (`scripts/gen2.sh`). |

## Brick-set concepts
Bricks are graphite and light grey with gold accents, plus printed tiles. Each box carries the real extended-sans HOFMANN wordmark. Gift greeting text is set in post, not by AI.

| # | Set | What you build | Why it lands with B2B partners |
|---|---|---|---|
| L1 ⭐ | **Hofmann Studio: P-shaped kitchen** (lead set, per Commander) | A small studio apartment diorama with an open-front cutaway room. A **P-shaped kitchen**: a U run plus a peninsula with bar stools. Built-in Hofmann hob, oven, hood, coffee machine and dishwasher, doors that open. A sofa corner and a window with snow. A New Year tree with gold ornaments. Two minifigures: a designer and a chef. | It's their actual business (kitchen makers, designers and builders) in miniature, at the apartment size they furnish most. |
| L2 | **New Year Yurt** | A Kazakh yurt on a snowy base, with oyu-örnek printed tiles on the felt walls. Inside: a dastarkhan and a small Hofmann kitchen corner. | Local and festive. It's the cultural piece the first batch failed to deliver. |
| L3 | **Coffee Machine Icon** | A desk-display, large-scale brick model of a Hofmann built-in coffee machine, with a printed plaque reading "HOFMANN · 2027" | A premium desk object for each partner, like the adult display sets |
| L4 | **Partner Showroom** | A modular Astana showroom diorama: kitchen display wall, a counter and minifigures of a builder, a designer and a kitchen maker | It celebrates the partnership itself. Modules could combine across partners. |

## Shots per set (3)
1. **Box art:** a product shot of the retail-style box with the built model on the front, `product_shot`
2. **Built model:** the finished build on a desk or shelf, studio-clean, `product_shot`
3. **Lifestyle:** a partner's hands building it at a designer desk, or the set displayed in a showroom, with a New Year mood, `lifestyle_scene` or `closeup_product_with_person`

**Order:** shot 2 first. Shots 1 and 3 use it as a reference so the set stays consistent.
**Cost:** 4 sets × 3 shots × 2 credits = **24 credits**, or 48 with 2 variants per shot.
