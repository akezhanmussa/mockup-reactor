# Hofmann — New Year 2027 merch mockups: brief

_Drafted 2026-11-30 from a grilling session. Status: **plan only, no generation yet.**_

## Client
**Hofmann** ([hofmann.kz](https://www.hofmann.kz/ru)): a Kazakhstan household-appliance brand. It sells built-in hobs, ovens, hoods, dishwashers and coffee machines, plus washers, fridges, microwaves, air conditioners and vacuums.
- Philosophy: **«Ценность комфорта»** (the value of comfort)
- It actively courts **B2B partners**: kitchen-furniture makers, interior designers and construction companies. It has a showroom in Astana.
- Brand facts and logos: [`brand/hofmann/`](../../brand/hofmann/palette.md)

## Constraints
| # | Constraint |
|---|---|
| C1 | Target is **New Year 2027**. The current priority is **mock design**, not production. |
| C2 | Budget is **$50 per merch item**, full landed cost. Items are bought in China. China sourcing and pricing are **out of scope for now**. |
| C3 | Mockups are generated with **Higgsfield**: CLI v1.2.2, workspace "Private", Plus plan, 1,200 credits at start. |

## Decisions (from grilling)
| Topic | Decision |
|---|---|
| Recipients | **B2B partners**: kitchen makers, designers, builders |
| Format | Single items **and** a gift-box variant of each |
| Quantity | Not decided yet; it doesn't affect the mockups |
| Brand source | Pulled from the website. `higgsfield-brandkit` is used **once** to lock the kit, then reused. |
| Creative latitude | **Bold and creative** is welcome, and not every item has to be appliance-tied. Every idea carries a one-line *why it's Hofmann*. |
| Purpose | **Pitch deck** for Hofmann approval. No supplier spec sheets. |
| Merch text | Logo, plus a bilingual RU/KZ line: «С Новым годом! / Жаңа жылыңыз құтты болсын!» |
| Number of ideas | **8 ideas** in the plan. The Commander picks which to generate. |
| Category mix | A mix of cozy home, kitchen and coffee ritual, gadgets, and wild cards |
| Visual styles | All three, **one style per idea**, spread across the 8 (see below). The strongest picked concept may later be rendered in all three as a style test. |
| Gift box | One **master box system** shared by all concepts |
| Shots per concept | 3: **hero lifestyle**, **clean product**, **gift box / unboxing** |
| Media | **Images only** for now. Video is deferred. |
| Credits | Cap the first pass at **about 300 credits**. **Approval gates:** (1) before the single brandkit call, (2) before each generation batch, with the shot list and exact `generate cost` total, (3) before any reroll. Max 2 rerolls per shot. |
| Repo | `brand/` plus `plans/2027-new-year/`. Push **straight to `main`** after the Commander's review. |

## Visual styles
| Code | Style | Look |
|---|---|---|
| **A** | Dark luxe | Graphite `#161616` and gold `#D6B56D`, a moody winter interior, warm tungsten light, snow outside the window |
| **B** | Scandinavian winter | Light oak, white and `#E4E4E4` grey, soft daylight, linen, pine branches, quiet and airy |
| **C** | Kazakh festive | Gold **oyu-örnek** ornament accents, a dastarkhan or yurt-inspired setting, felt textures, deep graphite plus gold. Respectful, not a costume. |

## Master gift box
A rigid graphite box (`#161616`), soft-touch finish, with the gold-foil HOFMANN wordmark centred on the lid. A thin gold oyu-örnek band wraps one edge. Inside: a graphite insert and a bilingual greeting card on gold-edged cream stock. Each concept's item sits in a fitted cut-out.

## Generation pipeline (per concept)
The merch doesn't exist yet, so the first shot creates the item and the others reuse it:
1. **Product shot** (`product_shot`), using `logo` as a reference image. This defines the item.
2. **Hero lifestyle** (`lifestyle_scene`, or `conceptual_product` for wild cards), using shot 1 as the reference.
3. **Gift box** (`product_shot` or `lifestyle_scene`), using shot 1 as the reference plus the master box reference.

Commands are in [`04-prompts.md`](04-prompts.md).
