# Ordnance Treasure Island — private web edition

## Before uploading
Use only information authorized for public release on commercial hosting. Private access does not authorize CUI, restricted ordnance manuals, official exam content or sensitive personnel records. Obtain command approval where applicable. The included 30 questions are demonstrations, not validated Navy questions. The certificate is an unofficial game achievement.

## Deploy (GitHub + Streamlit + PostgreSQL + Google login)
1. Create a private GitHub repository, e.g. `ordnance-treasure-island`. Upload the contents of this folder, including the hidden `.streamlit` directory. Do not upload real secrets. The main file is `app.py`.
2. Create a PostgreSQL database with a provider such as Neon or Supabase. Copy its SSL-enabled connection string. Use a dedicated database/user with permission to create tables. Keep credentials private; configure backups and check provider quotas and costs.
3. In Streamlit Community Cloud (https://share.streamlit.io), connect GitHub and select the repository, branch and `app.py`. Choose a unique app URL. Use private sharing and invite authorized users if your hosting plan supports it. The app also independently checks its own allowlist.
4. In Google Cloud Console (https://console.cloud.google.com/), configure OAuth consent and create a Web application OAuth client. Add the exact deployed URL followed by `/oauth2callback` as an authorized redirect URI. For local testing add `http://localhost:8501/oauth2callback`. If the OAuth app is in testing mode, add each authorized Google account as a test user. Follow Google's publishing/verification requirements if expanding access.
5. In Streamlit app settings / Advanced settings / Secrets, paste the contents of `.streamlit/secrets.example.toml` and replace every placeholder. Set `admin_emails` to your verified Google account(s). Generate a random cookie secret using `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Never commit these values. Deploy or reboot after saving secrets.
6. Sign in as an administrator. Open Administrator > Authorized players, grant access to each verified Google email, and invite them through the hosting platform if required. Test with an allowed and a non-allowed account before distributing the URL. Revoking in the app blocks subsequent requests; also revoke hosting invitations as appropriate. Admins are controlled by secrets, not the player list.
7. In Administrator > Question repository, download the template, replace demonstration questions with approved material, import, and delete the demo questions individually. Imported questions are stored in PostgreSQL, not GitHub. Export and back up regularly. The initial workbook seeds the database once only; redeploying does not restore deleted questions. Keep at least 27 unique questions and 26 prompts. Existing in-progress sessions retain their original question snapshot.

## Local run
Install Python 3.11 or 3.12, then `pip install -r requirements.txt`. Copy `.streamlit/secrets.example.toml` to `.streamlit/secrets.toml`, fill in credentials and use the localhost redirect URI. Run `streamlit run app.py`. A reachable PostgreSQL database and Google OAuth client are required even locally.

## Game and storage
Quest: first incorrect answer causes parachute death; third cumulative wrong answer causes death thereafter. 25 correct answers including the parachute question completes the quest. Study mode has no deaths and ends at 25 correct or when the unique pool is exhausted; restart for more study. Questions and prompts do not repeat within a run. Y buttons replace console keyboard prompts. The original workbook supplies prompt, failure and reward banks; edit those sheets and redeploy to change them. The database stores question edits, player allowlist, scores, deaths and completed rewards. Active game position is session-only; refreshing or disconnecting can lose the active run, but submitted scores remain. Leaderboard excludes study mode and shows partial email identifiers; admins see full emails. Printable HTML certificates can be saved as PDF via browser printing. Sound is optional; browser autoplay restrictions may require manually pressing play. Animations respect reduced-motion preferences except Streamlit's completion balloons.

## Verification checklist
- Confirm denied access for unlisted accounts and admin-only pages.
- Import valid workbook, reject malformed rows, skip duplicates; edit/delete and reboot to confirm persistence.
- Test parachute death, three wrong answers, study mode, 25 correct, leaderboard, certificate and mobile layout.
- Verify database backups and restore procedure before real use.

Build checks performed: Python syntax compilation and original 30-question import/export round trip. Live OAuth, database, browser and hosting integration have not been tested in this environment. Hosting availability, pricing and UI may change; verify provider terms before deployment.
