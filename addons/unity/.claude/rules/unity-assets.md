---
paths:
  - "Assets/**"
  - "ProjectSettings/**"
  - "Packages/**"
---

# Unity assets, scenes and settings

- **`.meta` files:** every new or renamed asset has its `.meta`; stage and commit them together. Never delete a `.meta` without its asset (this breaks GUID references).
- **Generated content:** a scene, prefab or asset that comes from an editor script → change the script and run it again; don't hand-edit the output.
- **Scenes and prefabs** are YAML. Avoid hand edits; if one is unavoidable, keep it minimal and say so on the Jira ticket.
- **Packages:** add or upgrade packages only through an approved ticket.
- Don't edit `Library/`, `Temp/`, `UserSettings/`, `*.csproj`, `*.slnx` (all generated). Leave `Assets/_Recovery/` alone: the owner decides.
