# Browser Profile

Every JobAgent browser workflow uses one fixed, verified Chrome profile:

```text
<repository>/data/browser_profile
```

The required Google account is `namansharma.techwork@gmail.com`. The path,
Chrome profile directory (`Default`), and user-data directory are not
configurable. Profile redirect variables are rejected unless they resolve to
the same fixed path. Chrome's normal user-data directory is never used.

All Playwright browser contexts are created by
`apps/browser/manager.py:shared_browser_context()`. It checks the profile
lock, launches system Chrome with `--password-store=basic`, and verifies the
Google account before yielding the context. A successful verification is
cached in the ignored marker file
`data/browser_profile/.jobagent_profile.json` for six hours. The marker stores
only the required email, verification time, and resolved profile path.

## Manual sign-in

Google sign-in must happen in ordinary Chrome because Google may reject a
Playwright-launched sign-in. Run:

```bash
python main.py --browser-login
```

This opens plain Chrome with the fixed profile and waits for you to sign in
manually. It does not automate login or solve challenges. After Chrome closes,
JobAgent verifies the account in the managed browser and writes the marker.
`--discovery-browser-login` remains an alias.

## Status and errors

```bash
python main.py --browser-profile-status
```

Status reports the resolved `user_data_dir` and `profile_path`, Chrome
executable/channel, existence, default-directory check, lock state,
`launchable`, cached marker email/age, and required email. It does not read
cookies, tokens, or page contents.

- `ProfileMissingError`: run `python main.py --browser-login` to create and
  sign in to the fixed profile.
- `ProfileInUseError`: close Chrome using `data/browser_profile`, then retry.
- `ForbiddenProfileError`: unset the conflicting profile environment variable;
  the profile cannot be redirected.
- `WrongAccountError`: sign in manually as the required account with
  `python main.py --browser-login`. Commands stop before their workflow runs.

Browser challenges are detected and left for the operator. The project does
not automate Google login, solve CAPTCHAs, or use stealth/bypass flags.
