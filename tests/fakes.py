"""
Playwright-free fake browser harness for the job-agent test suite.

Implements just enough of the sync Playwright surface used by
apps/jobboards/boards/*, apps/jobboards/career_pages.py and apps/outreach/linkedin_hr.py:

- FakePage: goto/url/wait_for_timeout/wait_for_load_state/locator/
  mouse.wheel/screenshot/close/fill/click/keyboard/wait_for_selector
- FakeLocator: count/nth/first/is_visible/get_attribute/inner_text/
  fill/click/set_input_files/wait_for/press/input_value/check/...
- FakeElement: attribute/text/children store that records clicks+fills

Configuration model: a dict mapping *exact selector strings* to lists of
FakeElement. Anything not in the dict behaves like an empty locator.
Optional `redirects` map url-prefix -> (target_url, once) to simulate
site redirects (e.g. login walls) on goto().
"""

from __future__ import annotations

from playwright.sync_api import TimeoutError as FakePlaywrightTimeout


class ActionNotAvailable(Exception):
    """Raised when an action is attempted on a missing element."""


class NullElement:
    """Stand-in for a missing element: reads are benign, actions raise."""

    def locator(self, selector):
        return FakeLocator([], selector)

    @property
    def first(self):
        return self

    def is_visible(self):
        return False

    def get_attribute(self, name, timeout=None):
        return None

    def inner_text(self, timeout=None):
        return ""

    def input_value(self, timeout=None):
        return ""

    def _raise(self, method):
        raise ActionNotAvailable(
            f"{method}() called on missing element"
        )

    def click(self, timeout=None):
        self._raise("click")

    def fill(self, value, timeout=None):
        self._raise("fill")

    def set_input_files(self, paths, timeout=None):
        self._raise("set_input_files")

    def wait_for(self, state=None, timeout=None):
        raise FakePlaywrightTimeout("wait_for on missing element")

    def press(self, key, timeout=None):
        self._raise("press")

    def check(self, timeout=None):
        self._raise("check")

    def type(self, text, delay=0):
        self._raise("type")

    def scroll_into_view_if_needed(self, timeout=None):
        pass

    def is_checked(self):
        return False

    def select_option(self, value=None, label=None, index=None):
        self._raise("select_option")

    def evaluate(self, expression, arg=None):
        return "div"


NULL_ELEMENT = NullElement()


class FakeElement:
    def __init__(
        self,
        tag="div",
        attrs=None,
        text="",
        children=None,
        visible=True,
        value="",
        on_click=None,
        enabled=True,
    ):
        self.tag = tag
        self.attrs = attrs or {}
        self._text = text
        self.children = children or {}
        self.visible = visible
        self.value = value
        self.on_click = on_click
        self.enabled = enabled
        self.clicks = 0
        self.fills: list[str] = []
        self.files: list[str] = []
        self.presses: list[str] = []
        self.checked = False

    # -- tree ---------------------------------------------------------

    def locator(self, selector):
        return FakeLocator(
            list(self.children.get(selector, [])), selector
        )

    @property
    def first(self):
        return self

    def nth(self, i):
        return self

    def count(self):
        # A FakeElement stands in for a single located element.
        return 1

    # -- reads --------------------------------------------------------

    def is_visible(self):
        return self.visible

    def is_enabled(self):
        return self.enabled

    def get_attribute(self, name, timeout=None):
        return self.attrs.get(name)

    def inner_text(self, timeout=None):
        return self._text

    def input_value(self, timeout=None):
        return self.value

    def is_checked(self):
        return self.checked

    def evaluate(self, expression, arg=None):
        # File inputs: mirror the el.files introspection used by the
        # form executor/verifier.
        if "el.files" in str(expression or ""):
            import os

            return [os.path.basename(str(p)) for p in self.files]
        return self.tag

    # -- actions (recorded) --------------------------------------------

    def click(self, timeout=None):
        self.clicks += 1
        if self.on_click is not None:
            self.on_click()

    def fill(self, value, timeout=None):
        self.fills.append(value)
        self.value = value

    def set_input_files(self, paths, timeout=None):
        if isinstance(paths, (list, tuple)):
            self.files.extend(paths)
        else:
            self.files.append(paths)

    def press(self, key, timeout=None):
        self.presses.append(key)

    def check(self, timeout=None):
        self.checked = True

    def uncheck(self, timeout=None):
        self.checked = False

    def type(self, text, delay=0):
        self._text += text

    def wait_for(self, state=None, timeout=None):
        pass

    def scroll_into_view_if_needed(self, timeout=None):
        pass

    def select_option(self, value=None, label=None, index=None, timeout=None):
        # Simulate a native select: the control value becomes the
        # chosen option value (or label when value is absent).
        if value is not None:
            self.value = value
        elif label is not None:
            self.value = label
        elif index is not None:
            try:
                options = self.children.get("option", [])
                self.value = options[index].attrs.get("value", "")
            except Exception:
                pass
        self.fills.append(f"select:{label if label is not None else value}")


class FakeLocator:
    def __init__(self, elements, selector=""):
        self._elements = list(elements)
        self.selector = selector

    def count(self):
        return len(self._elements)

    def all(self):
        return list(self._elements)

    def nth(self, i):
        if 0 <= i < len(self._elements):
            return self._elements[i]
        return NULL_ELEMENT

    @property
    def first(self):
        return self.nth(0)

    def is_visible(self):
        return self.first.is_visible()

    def get_attribute(self, name, timeout=None):
        return self.first.get_attribute(name, timeout=timeout)

    def inner_text(self, timeout=None):
        return self.first.inner_text(timeout=timeout)

    def input_value(self, timeout=None):
        return self.first.input_value(timeout=timeout)

    def click(self, timeout=None):
        self.first.click(timeout=timeout)

    def fill(self, value, timeout=None):
        self.first.fill(value, timeout=timeout)

    def set_input_files(self, paths, timeout=None):
        self.first.set_input_files(paths, timeout=timeout)

    def wait_for(self, state=None, timeout=None):
        self.first.wait_for(state=state, timeout=timeout)

    def press(self, key, timeout=None):
        self.first.press(key, timeout=timeout)

    def check(self, timeout=None):
        self.first.check(timeout=timeout)

    def type(self, text, delay=0):
        self.first.type(text, delay=delay)

    def scroll_into_view_if_needed(self, timeout=None):
        self.first.scroll_into_view_if_needed(timeout=timeout)

    def is_checked(self):
        return self.first.is_checked()

    def is_enabled(self):
        return self.first.is_enabled()

    def uncheck(self, timeout=None):
        self.first.uncheck(timeout=timeout)

    def select_option(self, value=None, label=None, index=None, timeout=None):
        self.first.select_option(
            value=value, label=label, index=index, timeout=timeout
        )

    def evaluate(self, expression, arg=None):
        return self.first.evaluate(expression, arg)


class FakeMouse:
    def __init__(self, wheels):
        self._wheels = wheels

    def wheel(self, dx, dy):
        self._wheels.append((dx, dy))


class FakeKeyboard:
    def __init__(self):
        self.presses: list[str] = []

    def press(self, key):
        self.presses.append(key)


class FakePage:
    def __init__(
        self,
        elements=None,
        url="about:blank",
        redirects=None,
        fail_goto=False,
    ):
        self.elements = elements or {}
        self._url = url
        # prefix -> (target_url, once)
        self.redirects: dict[str, tuple[str, bool]] = dict(redirects or {})
        self.fail_goto = fail_goto
        self.history: list[tuple[str, str | None, int | None]] = []
        self.wheels: list[tuple[int, int]] = []
        self.screenshots: list[dict] = []
        self.closed = False
        self.mouse = FakeMouse(self.wheels)
        self.keyboard = FakeKeyboard()
        self._content_html = ""

    def content(self):
        return self._content_html

    # -- url property (mutable) ---------------------------------------

    @property
    def url(self):
        return self._url

    @url.setter
    def url(self, value):
        self._url = value

    # -- navigation ----------------------------------------------------

    def goto(self, url, wait_until="load", timeout=None):
        self.history.append((url, wait_until, timeout))
        if self.fail_goto:
            raise RuntimeError(f"goto failed: {url}")
        for prefix in list(self.redirects):
            if url.startswith(prefix):
                target, once = self.redirects[prefix]
                if once:
                    del self.redirects[prefix]
                self._url = target
                return
        self._url = url

    def wait_for_timeout(self, ms):
        pass

    def wait_for_load_state(self, state="load", timeout=None):
        pass

    def wait_for_selector(self, selector, timeout=None, state=None):
        return None

    def screenshot(self, **kwargs):
        self.screenshots.append(kwargs)
        return b""

    def close(self):
        self.closed = True

    def is_closed(self):
        return self.closed

    # -- frames ---------------------------------------------------------
    # A FakePage doubles as its own main frame: auth_universal._frames()
    # iterates page.frames / page.main_frame and calls .locator() on each.

    @property
    def frames(self):
        return [self]

    @property
    def main_frame(self):
        return self

    # -- querying ------------------------------------------------------

    def locator(self, selector):
        return FakeLocator(list(self.elements.get(selector, [])), selector)

    def get_by_text(self, text, exact=False):
        return FakeLocator(
            list(self.elements.get(f"text:{text}", [])), f"text:{text}"
        )

    def get_by_role(self, role, name=None, exact=False):
        return FakeLocator(
            list(self.elements.get(f"role:{role}:{name}", [])),
            f"role:{role}:{name}",
        )

    def get_by_label(self, text, exact=False):
        return FakeLocator(
            list(self.elements.get(f"label:{text}", [])), f"label:{text}"
        )

    # -- page-level shortcuts ------------------------------------------

    def fill(self, selector, value, timeout=None):
        self.locator(selector).first.fill(value, timeout=timeout)

    def click(self, selector, timeout=None):
        self.locator(selector).first.click(timeout=timeout)


class FakeContext:
    """Minimal BrowserContext: hands out pages sharing one element map."""

    def __init__(self, pages=None, elements=None, redirects=None):
        self.pages = list(pages or [])
        self.elements = elements or {}
        self.redirects = redirects or {}

    def new_page(self):
        page = FakePage(
            elements=self.elements,
            redirects=self.redirects,
        )
        self.pages.append(page)
        return page
