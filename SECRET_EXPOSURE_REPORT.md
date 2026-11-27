# Secret-exposure cleanup

The prior project ZIP is treated as exposed because its example environment file contained a credential-shaped value. Its copies are not repaired or recalled by changing this workspace. The value is not reproduced in this report. Its validity and whether it was used cannot be determined from the workspace.

| Scope | Status |
| --- | --- |
| `.env.example` | A credential-shaped value was found and replaced with a placeholder; variable names and non-secret configuration were retained. |
| Other scanned workspace files and accessible ZIPs | No further matches were detected by the included heuristic scanner. The scan skips private local files and reports filenames only. The original retail dataset ZIP is present and was scanned; it is not evidence that the previously shared project ZIP is safe. |
| Git tracked files and history | The current directory is not in a Git worktree; there is no local tracked-file list or history available to inspect. Other checkouts, historical commits and previously distributed archives may still contain the value. No history was rewritten. |
| Existing private local files | `.env`, databases, backups and model files were not deleted, edited or printed. Ignore rules cover common credential, database, backup, export, archive, recording and model patterns; ignore rules do not untrack files that were already committed. Review any other checkout's tracked files and history separately. |
| Source-only sample ZIP | Created by `scripts/package_sample.py` from an explicit source/branding allowlist; it excludes all data directories, databases, backups, model files, archives and real environment files. It was independently scanned after creation. Its included notice explains that some dataset tests, sample data and local voice models must be supplied separately. |

Current app question and transaction extraction uses local Ollama; speech uses faster-whisper, Piper and eSpeak. The OpenAI SDK dependency and `services.llm.client()` helper remain, and that helper would use the API key if called. Static call-site inspection found no current application call to the helper. This is a code-path observation, not a guarantee about external integrations or other checkouts.

Reproduce the checks from the project root:

```powershell
$appPython = "$env:LOCALAPPDATA\fincopilot-free-venv\Scripts\python.exe"
& $appPython scripts\secret_scan.py
& $appPython -m unittest discover -s tests -p 'test_secret_packaging.py'
& $appPython scripts\package_sample.py --output dist\another-source-sample.zip
& $appPython scripts\secret_scan.py --archive dist\another-source-sample.zip
```

The scanner detects common key formats and sensitive assignments but cannot guarantee detection of every credential, encoded secret, binary content or private business record. The builder additionally uses a restrictive allowlist and verifies archive members; other independently created ZIPs are not automatically protected. Review intended files before sharing.

Account owner action: if the exposed value is an active OpenAI API key, locate it in the appropriate OpenAI Platform project's API-key dashboard and delete/revoke it. If its identity cannot be established, rotate the potentially affected project's keys. Create a replacement only where an integration actually needs one, update that integration privately, and review API usage and billing for unexpected activity. Contact OpenAI Support if unauthorized use is suspected. [OpenAI's account security guidance](https://help.openai.com/en/articles/8304786-keeping-your-openai-account-secure) describes revocation and usage review. No key was revoked or changed by this cleanup.
