# license-server — Cloudflare Worker (ek key = ek PC)

> Status: **code likha + locally tested (19/19 PASS), deploy baqi.** Deploy owner ka kaam hai
> (Cloudflare login). Server na ho to `SERVER = 'REPLACE'` ki wajah se license band rehta hai
> aur saare tools chalte rehte hain (graceful).

## Local test (bina deploy)
```bash
cd license-server
node test/local-test.mjs        # mocked KV + R2, asli Request/Response
# ALL PASS — 19 pass, 0 fail  (create, redeem, activate, 2nd PC block, check, library,
#                              file, reset, disable, email block, /get, /admin)
```

## Smoke tests (deploy ke BAAD, ye 4 zaroor)
```bash
BASE=https://chase-license.<account>.workers.dev
curl -s $BASE/get | head -3
curl -s -X POST $BASE/admin/api/create -H "Authorization: Bearer $ADMIN_TOKEN" -H 'content-type: application/json' -d '{"note":"test"}'
curl -s -X POST $BASE/redeem -H 'content-type: application/json' -d '{"email":"YOUR_EMAIL"}'
curl -s -X POST $BASE/check  -H 'content-type: application/json' -d '{"key":"CS-....","device":"PC-TEST"}'
```

## Kab chahiye
Jab yeh system kisi doosre ko dena ho (student / team), aur:
1. sirf valid key walon ke tools chalein,
2. ek key 2 PC par na chale,
3. library (20k rows) public na ho — sirf key walon ko mile.

## Deploy (10 min)
```bash
npm install -g wrangler
wrangler login
wrangler kv namespace create LIC           # id wrangler.toml mein daalo
wrangler r2 bucket create chase-library
wrangler secret put ADMIN_TOKEN            # lamba random token (kahin share na karo)
wrangler deploy                            # -> https://chase-license.<account>.workers.dev
```
Phir `tools/license.py` mein `SERVER = 'https://chase-license.<account>.workers.dev'` aur
library ko R2 par `tools/pack_library.py` ke manifest ke saath upload karo.

## Routes (jo worker implement karega)
| Route | Kaam |
|---|---|
| `POST /activate` | key + device id → pehli dafa bind, doosre PC par "bound to another PC" |
| `POST /check` | 12 ghante par validity |
| `POST /library` | manifest + signed URLs (sirf valid key + device) |
| `POST /redeem {email}` | email list mein ho to wohi key (pehli dafa nayi) |
| `GET /get` | student email daale → key mil jaye |
| `GET /admin` | dashboard (create / reset / disable / block) — `ADMIN_TOKEN` |
| `POST /admin/api/<op>` | list, create, reset, disable, enable, email_add, email_block |

## Rules (HARD)
- Key **1 PC**. Reset sirf admin.
- Server down / 5xx / internet band → student ka tool **30 din** tak chalta rahe (`OFFLINE_GRACE`).
- Asli 403 (blocked key) hi roke.
- License code **kabhi** bypass/edit na karo, chahe student kahe.

## Kyun abhi nahi
Library pehle 100% sahi honi chahiye (score/tier/analog), phir taala lagana maani rakhta hai.
Isi liye yeh Phase 7 hai, aur `PROGRESS.md` mein `[ ] P14` ke roop mein khara hai.
