# Design

Trader Fingerprint is a research tool. Its pages should read like a short technical report: plain words, numbers with units, one chart per claim, and notes in the margin. This file is written before any code or chart.

## Direction

- **Tufte first.** Thin lines, no boxes around charts, no gridlines heavier than a hairline, direct labels on the data instead of legends, small multiples when comparing archetypes.
- **NASA report second.** Numbered sections, a figure number and a one-line caption under every figure, units in every axis label, a plain "Limits" section next to every result.
- **Margin notes by hand.** Short notes and chart annotations are written in Prafull's hand with Ductus and placed in the margin or on the chart. Only the rendered images are committed. The handwriting samples and the style profile stay private on the author's machine.
- **No claims.** No chart title says a wallet "works". Titles say what was measured.

## Avoid

- More than one accent colour. No multi-hue gradients, glows, shadows or neon.
- Emoji, generic card grids, vague taglines.
- Inter, Roboto, Space Grotesk or Geist as the reading face.
- Rainbow line charts. Wallets are grey, the focal archetype or line is the accent.
- Diagrams over 9 nodes, diagonal connectors, or raw Mermaid renders.
- Em dashes and filler phrases in any text.

## Type

Two families only.

| Role | Family | Size |
| --- | --- | --- |
| Titles, figure captions | Source Serif 4 (or Source Serif Pro as a local fallback), 600 and italic | 28, 20, 16 px |
| Body, tables, axis labels, code | IBM Plex Sans 400/500, tabular figures | 12, 14, 16 px |

Scale: 12, 14, 16, 20, 28, 44. Nothing else. Spacing scale: 4, 8, 16, 24, 40, 64 px. Diagram geometry sits on a 4 px grid.

## Colour

| Token | Light | Dark | Job |
| --- | --- | --- | --- |
| paper | `#F6F2EA` | `#141311` | Ground |
| ink | `#1B1A18` | `#EFEAE0` | Text, lines |
| muted | `#5D5A53` | `#A9A398` | Secondary text, grey wallet lines |
| rule | `#D2CBBC` | `#3A3731` | Hairlines |
| accent | `#A3123A` | `#E2486E` | The focal line or node, one or two per figure |
| hand | `#1B2A6B` | `#9FB0F0` | Handwritten notes only (ink blue) |

The hand colour is the pen, not a second accent: it appears only on handwriting.

## Figures

Every figure ships twice, `*-light.png` and `*-dark.png`, and the README picks one with `<picture>` and `prefers-color-scheme`. Each figure is built from an SVG that follows the diagram-design checklist: accent on at most two elements, no shadows, right-angle connectors, labels on opaque masks, 4 px grid. The architecture diagram has 7 nodes. The archetype atlas is a scatter of wallets with the archetype names written by hand on the clusters.

## README

One banner, four badges that carry information (licence, python version, data source, status "no edge claimed"), results as tables from `results/summary.json`, figures in light and dark, a Limits section, and the preregistration linked at the top.

## Command line

Plain text output, one line per step, no colour codes, so a run can be pasted into an issue as it is. No author header.
