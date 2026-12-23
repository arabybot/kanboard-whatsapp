# WhatsApp notifications for Kanboard

[![Tests](https://github.com/arabybot/kanboard-whatsapp/actions/workflows/tests.yml/badge.svg)](https://github.com/arabybot/kanboard-whatsapp/actions/workflows/tests.yml)

A [Kanboard](https://kanboard.org) plugin that sends task notifications to WhatsApp from your own business number. It goes through [ArabyBot](https://arabybot.com/integrations/kanboard?lang=en) and Meta's official WhatsApp Business API, so there is no phone to keep connected and no browser session that logs out.

- **Each person** writes their own number and picks what they want to hear about, in Kanboard's own Notifications page.
- **Each project** can have numbers of its own that get every notification, up to ten.
- New tasks, moves, comments, subtasks, files, mentions and **overdue tasks**: everything Kanboard can tell by email.
- In the language of the person who receives it, with a link to the task.
- When a message is refused, work in Kanboard goes on and the reason is in its log.
- Settings in English, Arabic and French.

What arrives:

> Task update: Website: Fix the checkout
> Details: Sara moved the task #12 to the column "Done" https://board.example.com/task/12
> Sent by your Kanboard board.

## Requirements

Kanboard 1.2.40 or newer. Every change is tested on a running Kanboard 1.2.40, 1.2.50 and the latest version.

## Install

Download `WhatsApp-….zip` from the [latest release](https://github.com/arabybot/kanboard-whatsapp/releases/latest) and unpack it in Kanboard's `plugins` folder, so that you have `plugins/WhatsApp/Plugin.php`. With the plugin installer turned on, you can also install it from *Settings → Plugins → Plugin Directory* once it is listed there.

## Set it up

**1. In ArabyBot.** Connect your WhatsApp number, then create a send key under *Developer tools*. It starts with `abk_`. ArabyBot is a paid service; Meta charges template messages by the recipient's country.

**2. The template.** WhatsApp delivers a business message at any hour only when it uses a template Meta approved. Create one named `kanboard_task` in the *utility* category, with two variables:

> Task update: {{1}}
> Details: {{2}}
> Sent by your Kanboard board.

**3. In Kanboard**, as an administrator, open *Settings → Integrations → WhatsApp* and write the key. If your template has another name or language, write those too. Set *Settings → Application settings → Application URL* as well, so that messages carry a link to the task.

**4. People.** Each person opens *My profile → Integrations*, writes their number with the country code (`201001234567`), then ticks **WhatsApp** under *Notifications*. Now press **Send a test to my number** in the settings: Kanboard does not notify you of your own changes, so this is the quick way to see one arrive.

**5. A project's own numbers** (optional) are in *Project settings → Integrations*, and are turned on under the project's *Notifications*.

For overdue tasks, Kanboard's daily job must run: see [its documentation](https://docs.kanboard.org/v1/admin/cronjob/).

## Keep the key out of the database

Write it in Kanboard's `config.php`, and the field in the settings disappears:

```php
define('WHATSAPP_ARABYBOT_KEY', 'abk_…');
```

## When a message does not arrive

Look in [Kanboard's log](https://docs.kanboard.org/v1/admin/logs/) for lines that start with `WhatsApp:`. They show the first and last digits of the number, the answer and the reason. They never show the key.

- *HTTP 401 or 403*: the key is wrong or was turned off.
- *HTTP 404 or 422*: the template's name or language is not the one Meta approved.
- *Nothing in the log*: the person has not ticked WhatsApp under Notifications, or made the change themselves.

## What leaves your server

For each message: the phone number, the project's name, the task's title and number, what happened and by whom, up to 300 characters of the comment, and the link. Nothing is sent for people and projects that did not turn it on. People see only the comments their role may see, as with Kanboard's own notifications.

## Remove it

Delete `plugins/WhatsApp`. It makes no tables. Its settings stay in Kanboard's settings and metadata tables under names that start with `whatsapp_`.

## Tests

`python3 tests/e2e.py v1.2.60` starts that version of Kanboard in Docker, signs in, fills in the plugin's pages and works on tasks as two people, with a stand-in for the API.

---

Kanboard is Frédéric Guillot's project. This plugin is made by [ArabyBot](https://arabybot.com/?lang=en) and is not part of Kanboard. WhatsApp is a trademark of Meta. MIT licence.
