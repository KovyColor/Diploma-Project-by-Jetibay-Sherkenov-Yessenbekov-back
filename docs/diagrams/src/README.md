# Diagram sources

- Keep editable sources here (PlantUML `.puml`, draw.io `.drawio`, or Mermaid `.mmd`).
- Export readable versions to `../export/` (SVG preferred; PNG also fine). The thesis needs vector figures (ДП-AITU-19), so keep SVG/PDF exports.
- Use the same element names in all diagrams, the proposal and the requirements.
- File names: `07-01-system-context.*`, `07-02-use-case.*`, `07-03-component.*`.

## Current diagrams and how to re-export

| File | Diagram | Exports |
|---|---|---|
| `07-01-system-context.mmd` | System context | `../export/07-01-system-context.svg`, `.pdf` |
| `07-02-use-case.mmd` | Use cases (replaces `usecase.mermaid`, IDs aligned with 06) | `../export/07-02-use-case.svg`, `.pdf` |
| `07-03-component.mmd` | Components (draft), networks per ADR-002 | `../export/07-03-component.svg`, `.pdf` |

Re-export after every change (Mermaid CLI):

```
npx -p @mermaid-js/mermaid-cli mmdc -i 07-01-system-context.mmd -o ../export/07-01-system-context.svg
npx -p @mermaid-js/mermaid-cli mmdc -i 07-01-system-context.mmd -o ../export/07-01-system-context.pdf
```
