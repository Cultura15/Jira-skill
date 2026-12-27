# Evidence: capture, mark, post

Used by `/playtest` and `/done`. One picture proves one step.

## 1. Capture
Full-size pictures go to `Logs/playtests/<YYYY-MM-DD>-<@@PROJECT_KEY@@-n>/` (gitignored). Prefer the app's own or the browser tool's screenshot. On macOS, one window of any app:
```bash
tools/claude/evidence/capture-screenshot.sh list
tools/claude/evidence/capture-screenshot.sh "<app name>" Logs/playtests/<folder>/05-settings.png
```
It takes one window, never the whole screen. "Nothing captured" → the owner must allow Screen Recording; the step is **not tested** until then. Don't change that setting yourself.

## 2. Mark (macOS)
```bash
python3 tools/claude/evidence/annotate.py in.png docs/playtests/<folder>/03-settings.jpg \
  --status pass --caption "Settings opens centred with Sound and Video tabs" \
  --box 620,180,680,720,"Settings panel" --arrow 400,900,640,700,"Mute" --hide 1616,32,270,92
```
- `--status`: `pass`, `fail`, or `judge` (look, feel, sound: the owner decides).
- Mark what proves the step, usually one box. The caption says what is true, not what you hoped for.
- `--hide` covers names, emails, chat text and keys.
- **Look at the result** before you use it: right spot, nothing private, status matches the picture.
- At most 6 pictures per report. A before/after pair counts as two; `compare.py` puts them side by side.

Not on macOS → use the plain picture, and only when nothing in it is private.

## 3. Post to Jira
1. For each picture: `uploadAttachmentToJiraIssue` through `executeWrite`, with `issueIdOrKey` and the absolute `filePath`. Run the `uploadCommand` it returns within 2 minutes and keep `data.id`.
2. One comment with `addOrEditJiraIssueComment`, `contentFormat: "html"`: the comment text from jira.md as HTML, plus `inlineFileId`, `inlineFileCollection` and `inlineFileName` lists. Don't also attach the files: that makes duplicates.
3. Only pictures from `docs/playtests/`, never a full-size original: those aren't covered.
Upload fails → post the comment without pictures and say so in it.
