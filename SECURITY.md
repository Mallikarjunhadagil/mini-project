# Security guide - Farm Assistant

## What is protected in the code
| Risk | Protection |
|---|---|
| Passwords stolen from the database | Stored only as salted hashes (never readable). New passwords need 8+ characters with a letter and a number. |
| Guessing passwords | 8 wrong tries on one email, or 30 from one device, locks login for 15 minutes. Wrong email and wrong password give the same answer and take the same time. |
| Forged requests (CSRF) | Every form and every API call that changes data carries a secret token tied to the login session. |
| Stolen / guessed OTP codes | 6 digits, valid 10 minutes, 5 tries, used once, a new code every 45 s at most, 5 per hour. Stored only as a keyed hash. |
| Messages to the wrong person | Alerts go only to an email / phone the farmer proved they own with an OTP. Changing the phone number resets its verification. |
| Account takeover via "forgot password" | Reset needs the emailed OTP; the page gives the same answer for unknown emails; the code works once. |
| Session theft | Cookie is HttpOnly, SameSite=Lax, and Secure on the hosted (HTTPS) site; sessions expire after 7 days; session is renewed at login. |
| Browser attacks | Headers: nosniff, frame protection, strict referrer policy, HTTPS-only (HSTS) when hosted, geolocation limited to this site. |
| Remote code execution through the Flask debugger | Debug mode is OFF unless you set `FLASK_DEBUG=1`. Never set it on a public link or tunnel. |
| Reading another user's data | Role guards (farmer / buyer), ownership checks on orders, products, alerts and messages. Phone numbers are shown to others only if the owner agreed. |
| SQL injection | All queries use parameters. |
| Secrets in GitHub | `.gitignore` blocks `.env`, `.secret_key`, `farm.db`, uploads. Keys live only in `.env` or the host's dashboard. |
| Audit trail | `security_log` table records logins, failed logins, OTP and resets (never passwords or codes). Users see their own recent activity in Account & security. |

## What YOU must do (the code cannot do this)
1. **Never paste keys into chat, code or GitHub.** If a key was ever shared, regenerate it.
2. Turn on **2-step verification** for your GitHub, Render and Gmail accounts.
3. For email: Google Account > Security > 2-Step Verification > **App passwords**; use that 16-character password as `SMTP_PASSWORD`. For SMS, create an account with a provider and read its rules (Indian providers usually require DLT registration; I have not verified any provider's current terms or prices).
4. Set `CRON_TOKEN` (Render generates one) and give it to a free scheduler such as cron-job.org: `POST https://<your-app>/internal/run-alerts` with header `X-Cron-Token: <value>` every 30-60 minutes. A sleeping free Render service is woken by that call.
5. Use the hosted **HTTPS** address only. Do not run the app on a public tunnel with `FLASK_DEBUG=1`.
6. Back up `farm.db` regularly (it holds phone numbers and password hashes). Treat the backup as confidential.

## Honest limits
* Lockout counters live in memory of one server process, so they reset on restart and are per worker (the Render setup uses one worker).
* Phone numbers and emails are stored as normal text in SQLite (the app needs to read them). Disk encryption is up to the host; the free Render plan has no persistent disk anyway.
* No CAPTCHA, no firewall (WAF) and no login by OTP yet; OTP is used for verifying contacts and resetting passwords.
* Admins (`ADMIN_EMAILS`) can see everything in the admin page: choose them carefully.
* SMS / email delivery was tested only with simulated senders here, not with a real SMTP or SMS account.
