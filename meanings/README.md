# Lyric meanings

One sentence per song and language, written by a Sonara user's AI: what the song's words are about
and how they feel. Sonara shows them to people who have no AI connected, so the AI is asked about
each song once instead of once per person.

- `meanings/<language>/<xx>.json`: `{ "<song id>": "<sentence>" }`, where the song id is the md5 of
  `title|artist` (lower case, spaces squeezed) and `xx` its first two hex digits.
- They arrive through the contribution form (text `meaning|<lang>|<title>|<artist>`, outcome
  `meaning:<sentence>`) and `tools/import_form.py` adds them; the workflow does it daily once the
  form's response sheet is published as CSV (secret `FORM_CSV_URL`).
- Only these sentences are kept here, never lyrics or translations of lyrics (those are under
  copyright). The first sentence for a song stays; links and odd lengths are dropped.
