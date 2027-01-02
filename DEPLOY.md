# Putting the booking site online

This guide puts the site on a small Ubuntu server (a VPS) at
`booking.jettoflytravels.com`. Do it only after Jettofly agrees on the
hosting and the domain.

Think of the server like a shop building:

- **Nginx** is the front door. Every visitor comes in through it, and it
  handles https.
- **Gunicorn** is the shop assistant who runs the app and serves visitors.
- **systemd** is the manager who opens the shop each morning and calls the
  assistant back if they walk off.
- **PostgreSQL** is the filing cabinet where bookings are kept.
- **cron** is the alarm clock for timed jobs: reminders, clean-ups and backups.

## What you need first

- An Ubuntu 24.04 server with at least 1 GB of memory, and its IP address
- Access to the DNS settings for jettoflytravels.com
- An email account that can send mail by SMTP (for example Zoho Mail,
  Google Workspace or an email service such as Brevo or Postmark),
  for `bookings@jettoflytravels.com`
- The Amadeus keys, once Amadeus approves Jettofly

## Step 1: Point the address at the server

In the DNS settings for jettoflytravels.com, add an **A record**:

| Name | Value |
| --- | --- |
| `booking` | the server's IP address |

It can take up to an hour to work.

## Step 2: Install the programs

Sign in to the server (`ssh root@SERVER-IP`) and run:

```
apt update && apt upgrade -y
apt install -y python3-venv python3-pip nginx postgresql git certbot python3-certbot-nginx ufw
ufw allow OpenSSH && ufw allow "Nginx Full" && ufw enable
```

The last line is a firewall: only ssh and the website are open.

## Step 3: Make a user and a database

```
adduser --disabled-password --gecos "" jettofly
sudo -u postgres createuser jettofly
sudo -u postgres createdb -O jettofly jettofly
sudo -u postgres psql -c "ALTER USER jettofly PASSWORD 'CHOOSE-A-LONG-PASSWORD';"
```

## Step 4: Get the code

```
su - jettofly
git clone https://github.com/mathiang-mathew/jettofly-booking.git
cd jettofly-booking
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt -r requirements-server.txt
mkdir -p ~/backups
```

## Step 5: Make the settings file

```
cp .env.example .env
nano .env
```

Set these. Never paste the real values into a chat or into the code.

| Setting | Value on the server |
| --- | --- |
| `FLASK_SECRET_KEY` | a new long random text: `python3 -c "import secrets; print(secrets.token_hex(32))"` |
| `DATABASE_URL` | `postgresql://jettofly:THE-PASSWORD@localhost/jettofly` |
| `SITE_URL` | `https://booking.jettoflytravels.com` |
| `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USERNAME`, `MAIL_PASSWORD` | from the email provider |
| `STAFF_ALERT_EMAIL` | the Jettofly inbox that should hear about new bookings |
| `BANK_ACCOUNT_NAME`, `BANK_ACCOUNT_NUMBER`, `BANK_NAME`, `BANK_BRANCH`, `BANK_BRANCH_CODE`, `BANK_SWIFT`, `BANK_CORRESPONDENT_NAME`, `BANK_CORRESPONDENT_SWIFT`, `BANK_CORRESPONDENT_ACCOUNT` | Jettofly's USD account, exactly as on the Ecobank form. Check it twice: customers send money to it |
| `PEAK_SEASON`, `URGENT_DAYS` | as agreed with Jettofly |
| `SECURE_COOKIES` | `1` |
| `BEHIND_PROXY` | `1` |
| `AMADEUS_SAVE_REPLIES` | `0` |
| `FLASK_DEBUG` | `0` |
| `FLIGHT_DATA`, `AMADEUS_*` | `mock` until the keys arrive, then `amadeus` |

Lock the file so only this user can read it: `chmod 600 .env`

Then check everything works:

```
python3 -m pytest
```

## Step 6: Make the staff accounts

For each staff member:

```
flask --app app create-staff
```

It asks for a username, name and password, then shows a setup key. The
staff member adds it in Google Authenticator or Microsoft Authenticator on
their phone ("Enter a setup key"). From then on, signing in at
`/staff/login` needs the password and the 6-digit code from the app.

If someone loses their phone: `flask --app app staff-new-code USERNAME`

## Step 7: Start the site

Go back to the root user (`exit`), then:

```
cp /home/jettofly/jettofly-booking/deploy/jettofly.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now jettofly
systemctl status jettofly
```

`status` should say **active (running)**.

## Step 8: Open the front door

```
cp /home/jettofly/jettofly-booking/deploy/nginx.conf /etc/nginx/sites-available/jettofly
ln -s /etc/nginx/sites-available/jettofly /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
chmod 755 /home/jettofly
nginx -t && systemctl reload nginx
certbot --nginx -d booking.jettoflytravels.com
```

Certbot gets a free https certificate and renews it by itself.
Open https://booking.jettoflytravels.com to check.

## Step 9: Set the timed jobs

```
su - jettofly
crontab -e
```

Paste the lines from `deploy/crontab.txt` and save. They send payment
reminders every 15 minutes, remove old personal details each night, and
back up the database each night.

## Step 10 (optional): Cloudflare Turnstile

If bots start holding seats, add the free "not a robot" check:

1. In the Cloudflare dashboard, open **Turnstile** and add the site
   `booking.jettoflytravels.com`.
2. Put the two keys in `.env` as `TURNSTILE_SITE_KEY` and
   `TURNSTILE_SECRET_KEY`.
3. `systemctl restart jettofly`

The check then appears on the booking and Manage booking forms.

## Updating the site later

```
su - jettofly
cd jettofly-booking
git pull
source venv/bin/activate
pip install -r requirements.txt -r requirements-server.txt
python3 -m pytest
exit
systemctl restart jettofly
```

## When something goes wrong

| Problem | Where to look |
| --- | --- |
| The site shows an error | `journalctl -u jettofly -n 100` |
| Emails do not arrive | the same log, lines starting "Email to" |
| Reminders do not go out | `/home/jettofly/cron.log` |
| Nginx will not start | `nginx -t` |

## Restoring a backup

```
gunzip -c /home/jettofly/backups/jettofly-2027-01-15.sql.gz | psql jettofly
```

Do this only into an empty database, and stop the site first
(`systemctl stop jettofly`).
