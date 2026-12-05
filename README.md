# buddy-skills

Shared skill library for Buddy agents.

## rea_big
Reverse-engineer an APK of ANY size end to end: pull the APK from phone storage
over localhost (sha256-verified), then the full REA pipeline - rebrand, new
package id, logo (user's or designed via potrace), theme engine work, launch
toast, build with aapt2, sign, install on device, verify launch + crash buffer.

Invocation: `/rea_big <phone-path-or-url> [name=...] [package=com.suleiman.<name>] [logo=keep|mine|design|<image>] [toast="..."]`

Templates: `templates/upload_server.py` (persistent PUT server), `templates/Branding.smali` (launch-toast smali template).
