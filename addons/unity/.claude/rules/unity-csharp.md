---
paths:
  - "Assets/**/*.cs"
  - "Assets/**/*.asmdef"
---

# Unity C# rules

- **Assemblies:** keep the existing direction of asmdef references. A new reference between features needs the owner's OK.
- **Static state:** "Enter Play Mode Options" may skip domain reload. Reset every static field in a `[RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]` method.
- **IL2CPP / stripping:** types used only through reflection or JSON must be preserved. Update `link.xml` when you add such types.
- **Order in a class:** fields, then `Awake` → `OnEnable` → `Start` → `Update` → `OnDisable` → `OnDestroy`, then public members, then private helpers.
- **Serialized names:** never rename a `[SerializeField]` field without `[FormerlySerializedAs]`.
- **Async:** no blocking waits on the main thread; network calls have a timeout and a user-facing error.
- **Avoid:** `Find*` in `Update`; `Debug.Log` of tokens, passwords or user ids.
- Editor-only code goes in an `Editor` folder or assembly, or behind `#if UNITY_EDITOR`.
- Give testable UI elements a stable `name`; tests find them by it.
