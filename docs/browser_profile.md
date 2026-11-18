# Browser Profile Configuration

All JobAgent browser commands use one persistent browser profile, including
discovery and application workflows. Sign in to that profile once with
`namansharma.techwork@gmail.com`; all commands then share its session.

## Why not the normal Chrome profile?

Chrome 136+ ignores `--remote-debugging-port` and `--remote-debugging-pipe`
when the user-data directory is Chrome's default
(`~/.config/google-chrome` on Linux). This is a deliberate security change
that protects profile cookies from remote-debugging attacks. Playwright
therefore cannot attach to the default profile: Chrome opens, but the
automation connection times out.

The manager detects this case and fails fast with an explanatory
`RuntimeError` instead of hanging (see
`_default_chrome_user_data_dirs`).

## Configuration

Environment variables (loaded from `.env` via Django settings):

| Variable | Purpose |
| --- | --- |
| `JOBAGENT_BROWSER_USER_DATA_DIR` | Shared browser user-data root. Must not be Chrome's default directory. |
| `JOBAGENT_BROWSER_PROFILE_DIRECTORY` | Profile subdirectory inside the root, e.g. `Profile 1`. |
| `JOBAGENT_BROWSER_EXECUTABLE_PATH` | Optional browser executable, e.g. `/usr/bin/google-chrome-stable`. |
| `JOBAGENT_BROWSER_CHANNEL` | Optional Playwright channel, e.g. `chrome`. |
| `JOBAGENT_APPLICATION_PROFILE` | Shared JobAgent profile, used when no Chrome root is configured. |
| `JOBAGENT_APPLICATION_HEADLESS` | `false` keeps the authenticated browser visible. |

When `JOBAGENT_BROWSER_USER_DATA_DIR` is unset, every role uses
`JOBAGENT_APPLICATION_PROFILE` (`data/browser_profile` by default).
`JOBAGENT_DISCOVERY_PROFILE` is ignored for compatibility; it cannot redirect
browser commands to another profile.

## Concurrency and locks

Chrome's `SingletonLock` is treated as follows:

- a lock pointing at a **live** local PID raises `RuntimeError`; close that
  browser before launching JobAgent;
- a lock pointing at a **dead** PID is logged as stale and left in place;
  Chrome itself takes the stale lock over.

Locks are never deleted or rewritten by JobAgent.

## Manual sign-in

The shared profile is persistent. If a site needs a one-time manual
sign-in, open it in a visible window and sign in there:

```bash
venv/bin/python main.py --browser-login
```

The command opens the configured profile, prints the resolved profile path,
and waits for you to press ENTER before closing the browser. It **never**
reads, types or stores a credential — the operator signs in by hand and
Chrome persists the session in the profile.

Discovery sites use the same session. `--discovery-browser-login` is retained
as a compatibility alias, but the standard sign-in command is:

```bash
venv/bin/python main.py --browser-login
```

This opens the configured shared profile visibly. Sign into
`namansharma.techwork@gmail.com` there; discovery and application commands
will use that session.

The same applies to the Indeed board: the adapter never types credentials
into a login form. If the Indeed session is missing, the run reports it and
continues with the public (signed-out) result cards; sign in manually with
`--browser-login` when personalised results are required.

## Verification

`chrome://version` shows the active `Profile Path`. A run is using the
configured profile only when that path is under
`JOBAGENT_BROWSER_USER_DATA_DIR/<profile directory>`.

`python main.py --browser-profile-status` prints the resolved profile
(root, profile directory, executable, channel, existence, default-directory
check, lock state) and whether the profile is launchable. It reads no
cookies, tokens, passwords or account material.

## Tests

```bash
venv/bin/python -m pytest tests/test_browser_profile_config.py \
  tests/test_browser_manager.py tests/test_indeed_browser_discovery.py -q
```

The profile tests use a fake Playwright and never open a real browser.
