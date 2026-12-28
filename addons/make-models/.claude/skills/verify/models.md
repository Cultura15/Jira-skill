# Model checks

New or changed model files (`.glb`, `.fbx`) made with `/make-model`: `python3 tools/claude/models/check_model.py <type> <close> <far versions>`.
`OVER` fails the check, unless the ticket holds the owner's yes for that model. `CAN'T CHECK` is "not checked", never a pass.
