"""
RemindME - Email Notification Script
=====================================
Sends daily email reminders to users for:
    - Upcoming subscription renewals
    - Expiring free trials
    - Pending general tasks

Designed to run once per day via Render Cron Job (00:00 UTC).
An entry is emailed when its reminder window opens, on each of the last
3 days, and on the day itself (see should_email).

For testing, set TEST_MODE=True to include every active entry regardless
of dates, and TEST_EMAIL to check a single user instead of all of them.

Author  : Georgios Toumpoglou
Stack   : Python, Flask-SQLAlchemy, Brevo API
"""

import os
from datetime import date
import requests
from dotenv import load_dotenv
from markupsafe import escape

# Load environment variables from .env
load_dotenv()

# ── Configuration ──────────────────────────────────────────────────────────────
BREVO_API_KEY      = os.getenv('BREVO_API_KEY', '').strip()
BREVO_FROM_EMAIL   = os.getenv('BREVO_FROM_EMAIL', '').strip()  # sender verified in Brevo
BREVO_API_URL      = 'https://api.brevo.com/v3/smtp/email'
TEST_MODE          = os.getenv('TEST_MODE', 'False').lower() == 'true'
TEST_EMAIL         = os.getenv('TEST_EMAIL', '')  # used only when TEST_MODE is on
SITE_URL           = 'https://remindme-jmwy.onrender.com'
# ──────────────────────────────────────────────────────────────────────────────

# Bootstrap Flask app context so we can access the database
from main import app, get_currency_symbol, refresh_entries, days_text, days_badge
from models import User, Subscription, FreeTrial, Reminder


def should_email(days_left, reminder_days):
    """
    Decides whether an entry belongs in today's email:
        - on the day its reminder window opens (e.g. exactly 30 days before)
        - on each of the last 3 days and on the day itself
    Overdue entries are not emailed; the dashboard keeps showing overdue tasks.
    """
    if TEST_MODE:
        return True
    return days_left == reminder_days or 0 <= days_left <= min(3, reminder_days)


def build_email_body(user, notifications):
    """
    Builds the HTML email body for a user's notifications.
    Each notification is rendered as a styled card.
    Returns the full HTML string.
    """
    # Notification cards HTML
    # escape() turns text typed by the user into plain text, so it cannot act as HTML
    cards_html = ''
    for notif in notifications:

        # Icon and border colour based on notification type
        if notif['type'] == 'subscription':
            icon   = '🔔'
            border = '#0BA9EA'
        elif notif['type'] == 'free_trial':
            icon   = '⏳'
            border = '#e05c5c'
        else:
            icon   = '📋'
            border = '#17C3B2'

        # Red badge if <= 3 days left
        badge_color = '#e05c5c' if notif['days_left'] <= 3 else '#0BA9EA'

        cards_html += f"""
        <div style="background:#B9EDF7; border-left:4px solid {border};
                    border-radius:10px; padding:16px 20px; margin-bottom:14px;">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <span style="font-size:1rem; font-weight:700; color:#5D576B;">
                    {icon} {escape(notif['title'])}
                </span>
                <span style="background:{badge_color}; color:white; border-radius:20px;
                             padding:3px 12px; font-size:0.8rem; font-weight:700;
                             white-space:nowrap; flex-shrink:0; margin-left:12px;">
                    {notif['badge']}
                </span>
            </div>
            <p style="margin:6px 0 0; font-size:0.88rem; color:#5D576B;">
                {escape(notif['description'])}
            </p>
        </div>
        """

    total = len(notifications)
    subtitle = f"You have <strong>{total}</strong> upcoming reminder{'s' if total != 1 else ''}."

    return f"""
    <html>
    <body style="font-family: Arial, sans-serif; background:#DCF5FA;
                 margin:0; padding:0;">
        <div style="max-width:600px; margin:30px auto; background:#ffffff;
                    border-radius:16px; overflow:hidden; box-shadow:0 2px 12px rgba(0,0,0,0.08);">

            <!-- Header -->
            <div style="background:#DCF5FA; padding:28px 32px; text-align:center;">
                <img src="{SITE_URL}/static/img/logo.png"
                     alt="RemindME" height="50"
                     style="display:block; margin:0 auto 10px;">
                <p style="margin:0; color:#5D576B; font-size:0.95rem;">
                    Daily Notifications
                </p>
            </div>

            <!-- Body -->
            <div style="padding:28px 32px;">
                <p style="color:#5D576B; font-size:1rem; margin-bottom:6px;">
                    Hi <strong>{escape(user.name)}</strong>,
                </p>
                <p style="color:#0BA9EA; font-size:0.9rem; font-style:italic;
                           margin-bottom:24px;">
                    {subtitle}
                </p>

                {cards_html}

                <p style="color:#5D576B; font-size:0.85rem; margin-top:24px;">
                    Log in to <a href="{SITE_URL}" style="color:#0BA9EA;">RemindME</a>
                    to manage your subscriptions and tasks.
                </p>
            </div>

            <!-- Footer -->
            <div style="background:#DCF5FA; padding:16px 32px; text-align:center;
                        border-top:1px solid rgba(93,87,107,0.1);">
                <p style="margin:0; font-size:0.78rem; color:#5D576B; opacity:0.7;">
                    © 2026 RemindME — Developed by GToumb<br>
                    You are receiving this email because you have an active RemindME account.<br>
                    <span style="color:#e05c5c;">If you don't see future emails in your inbox, please check your spam folder.</span>
                </p>
            </div>

        </div>
    </body>
    </html>
    """


def send_email(to_email, subject, html_body):
    """
    Sends an HTML email through the Brevo API.
    Returns True on success, False on failure.
    """
    try:
        # One HTTP request: the key goes in the headers, the email itself in the JSON body
        response = requests.post(
            BREVO_API_URL,
            headers = {'api-key': BREVO_API_KEY, 'accept': 'application/json'},
            json    = {
                'sender'      : {'name': 'RemindME', 'email': BREVO_FROM_EMAIL},
                'to'          : [{'email': to_email}],
                'subject'     : subject,
                'htmlContent' : html_body
            },
            timeout = 30
        )
        if response.ok:  # any 2xx status code
            print(f"  ✓ Email sent to {to_email}")
            return True

        # Brevo explains the problem in the response body (wrong key, unverified sender, ...)
        print(f"  ✗ Failed to send to {to_email}: {response.status_code} {response.text}")
        return False
    except requests.RequestException as e:
        print(f"  ✗ Failed to send to {to_email}: {e}")
        return False


def check_user(user):
    """
    Checks all subscriptions, free trials, and reminders for a given user.
    Builds a list of notifications and sends an email if there are any.

    In TEST_MODE: sends email regardless of reminder_days (includes all active entries).
    In normal mode: includes only the entries that should_email() selects for today.
    """
    notifications = []
    symbol        = get_currency_symbol(user.currency)
    today         = date.today()

    # Move past dates forward first, even if the user has not visited the site
    refresh_entries(user.id)

    # ── Subscriptions ──────────────────────────────────────────────────────────
    subs = Subscription.query.filter_by(user_id=user.id, status='active').all()
    for sub in subs:
        days_left = (sub.renewal_date - today).days
        if should_email(days_left, sub.reminder_days):
            notifications.append({
                'type'       : 'subscription',
                'title'      : f'Your {sub.name} subscription renews {days_text(days_left)} ({sub.renewal_date.strftime("%d/%m/%Y")})',
                'description': f'{"Auto-renewal is ON." if sub.auto_renew else "Auto-renewal is OFF — remember to renew manually!"} Cost: {symbol}{sub.cost:.2f}',
                'days_left'  : days_left,
                'badge'      : days_badge(days_left)
            })

    # ── Free Trials ────────────────────────────────────────────────────────────
    trials = FreeTrial.query.filter_by(user_id=user.id, status='active').all()
    for trial in trials:
        days_left = (trial.expiry_date - today).days
        if should_email(days_left, trial.reminder_days):
            if trial.cost_after:
                if trial.trial_type == 'service':
                    desc = f'You will be charged {symbol}{trial.cost_after:.2f} automatically after expiry.'
                else:
                    desc = f'You will need to purchase it for {symbol}{trial.cost_after:.2f}.'
            else:
                desc = 'No charge after expiry.'
            notifications.append({
                'type'       : 'free_trial',
                'title'      : f'Your free trial of {trial.name} expires {days_text(days_left)} ({trial.expiry_date.strftime("%d/%m/%Y")})',
                'description': desc,
                'days_left'  : days_left,
                'badge'      : days_badge(days_left)
            })

    # ── General Tasks ──────────────────────────────────────────────────────────
    tasks = Reminder.query.filter_by(user_id=user.id, status='pending').all()
    for task in tasks:
        days_left = (task.due_date - today).days
        if should_email(days_left, task.reminder_days):
            notifications.append({
                'type'       : 'general_task',
                'title'      : f'Task "{task.title}" {"is due " + days_text(days_left) if days_left >= 0 else "is overdue"} ({task.due_date.strftime("%d/%m/%Y")})',
                'description': task.notes if task.notes else 'Mark it as done once completed.',
                'days_left'  : days_left,
                'badge'      : days_badge(days_left)
            })

    # Sort by urgency — most urgent first
    notifications.sort(key=lambda x: x['days_left'])

    # Send email only if there are notifications
    if notifications:
        subject   = f'RemindME — You have {len(notifications)} upcoming reminder{"s" if len(notifications) != 1 else ""}'
        html_body = build_email_body(user, notifications)
        send_email(user.email, subject, html_body)
    else:
        print(f"  — No notifications for {user.email}")


def run():
    """
    Main entry point.
    Loops through all users and sends notification emails where applicable.
    """
    print(f"\n{'='*50}")
    print(f"RemindME Notifier — {date.today().strftime('%d/%m/%Y')}")
    print(f"Mode: {'TEST (sending all)' if TEST_MODE else 'PRODUCTION'}")
    print(f"{'='*50}\n")

    with app.app_context():
        query = User.query
        if TEST_MODE and TEST_EMAIL:
            query = query.filter_by(email=TEST_EMAIL)
        users = query.all()
        print(f"Checking {len(users)} user(s)...\n")
        for user in users:
            print(f"→ {user.name} ({user.email})")
            check_user(user)

    print(f"\n{'='*50}")
    print("Done!")
    print(f"{'='*50}\n")


if __name__ == '__main__':
    run()
