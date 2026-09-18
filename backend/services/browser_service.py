"""Thread-isolated synchronous Playwright service for Calling Buddy."""
import asyncio, json, re, time, urllib.parse, uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, Optional
from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright


class BrowserService:
    _instance: Optional["BrowserService"] = None
    TASK_BUDGET_SECONDS, OPERATION_TIMEOUT_MS = 7.0, 4500

    def __init__(self):
        self.playwright: Optional[Playwright] = None; self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None; self.page: Optional[Page] = None
        self._pages: Dict[str, Page] = {}; self._active_key: Optional[str] = None
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="PlaywrightWorker")
        self._session_id = None; self._task_id = None; self._deadline = 0.0; self._generation = 0
        self.live_status = {"state": "idle", "message": "Ready", "task_id": ""}

    @classmethod
    def get_instance(cls):
        if cls._instance is None: cls._instance = cls()
        return cls._instance

    def _out(self, status, action, message, **data):
        self.live_status = {"state": "completed" if status == "success" else "failed" if status != "success" else "working", "message": message, "task_id": self._task_id or "", "action": action}
        return json.dumps({"status": status, "action": action, "message": message,
                           "task_id": self._task_id or "", **data})

    def _begin_sync(self, session_id="", task_id=""):
        self._session_id = session_id or self._session_id or "default"; self._task_id = task_id or uuid.uuid4().hex
        self._deadline = time.monotonic() + self.TASK_BUDGET_SECONDS; self._generation += 1
        return self._out("success", "begin_browser_task", "Browser task accepted.", session_id=self._session_id, deadline_seconds=7)

    def _prepare(self, session_id="", task_id="", new=False):
        # Explicit IDs establish ownership. Legacy clients retain one context for a
        # multi-step command until the shared budget expires.
        # A caller that does not provide an ID is a new top-level request. Multi-step
        # orchestrators explicitly retain the ID returned by begin_task.
        if new or not task_id or task_id != self._task_id or time.monotonic() >= self._deadline: self._begin_sync(session_id, task_id)
        return self._task_id, self._generation

    def _remaining(self): return max(1, min(self.OPERATION_TIMEOUT_MS, int((self._deadline-time.monotonic())*1000)))
    def _expired(self, action): return self._out("failed", action, "The 7-second task budget expired; ready for the next request.") if time.monotonic() >= self._deadline else None
    def _current(self, task, generation): return task == self._task_id and generation == self._generation

    def _invalidate(self):
        self.page = None; self._pages.clear(); self._active_key = None; self.context = None; self.browser = None; self.playwright = None

    def _context(self):
        try:
            if self.context: _ = self.context.pages; return self.context
        except Exception: self._invalidate()
        if not self.playwright: self.playwright = sync_playwright().start()
        if not self.browser or not self.browser.is_connected(): self.browser = self.playwright.chromium.launch(headless=False, args=["--start-maximized", "--no-sandbox"])
        self.context = self.browser.new_context(no_viewport=True); self.context.set_default_timeout(self.OPERATION_TIMEOUT_MS)
        return self.context

    def _active(self):
        if self.page and not self.page.is_closed(): return self.page
        for key, candidate in list(self._pages.items()):
            if candidate.is_closed(): self._pages.pop(key, None)
            else: self.page, self._active_key = candidate, key; return candidate
        self.page = self._context().new_page(); self._pages["blank"] = self.page; self._active_key = "blank"; return self.page

    def _site(self, name):
        raw=name.strip(); aliases={"amazon":("amazon","https://www.amazon.in/"),"amazon india":("amazon","https://www.amazon.in/"),"youtube":("youtube","https://www.youtube.com/"),"google":("google","https://www.google.com/"),"google maps":("google-maps","https://www.google.com/maps/"),"maps":("google-maps","https://www.google.com/maps/")}
        if raw.lower() in aliases: return aliases[raw.lower()]
        url=raw if re.match(r"https?://",raw,re.I) else ("https://"+raw if "." in raw else "https://www.google.com/search?q="+urllib.parse.quote_plus(raw))
        return urllib.parse.urlparse(url).netloc.lower().removeprefix("www.") or raw.lower(),url

    def _failure(self, action, exc):
        text=str(exc)
        if "closed" in text.lower() or "target" in text.lower():
            self._invalidate(); return self._out("recoverable_failure",action,"Browser closed unexpectedly. The next command will create a fresh browser.")
        return self._out("recoverable_failure",action,f"Browser action could not complete: {exc}")

    def _open_sync(self, website, task_id="", session_id="", new=True):
        task,generation=self._prepare(session_id,task_id,new); expired=self._expired("open_website")
        if expired:return expired
        self.live_status={"state":"working","message":f"Opening {website}...","task_id":task,"action":"open_website"}
        key,url=self._site(website)
        try:
            existing=self._pages.get(key)
            if existing and not existing.is_closed():
                self.page,self._active_key=existing,key; existing.bring_to_front()
                return self._out("success","open_website",f"Activated existing {website} tab.",website=website,url=existing.url,title=existing.title(),tab_key=key,reused_tab=True)
            page=self._context().new_page(); page.goto(url,timeout=self._remaining(),wait_until="domcontentloaded")
            if not self._current(task,generation): page.close(); return self._out("failed","open_website","Discarded stale browser result.")
            self._pages[key]=page; self.page=page; self._active_key=key
            return self._out("success","open_website",f"Opened {website} in a new tab.",website=website,url=page.url,title=page.title(),tab_key=key,reused_tab=False)
        except Exception as exc:return self._failure("open_website",exc)

    def _search_sync(self, query, site="", task_id="", session_id=""):
        task,generation=self._prepare(session_id,task_id); expired=self._expired("browser_search")
        if expired:return expired
        self.live_status={"state":"working","message":f"Searching for {query}...","task_id":task,"action":"browser_search"}
        try:
            if site:
                key,_=self._site(site); found=self._pages.get(key)
                if found and not found.is_closed(): self.page,self._active_key=found,key
                else:
                    opened=json.loads(self._open_sync(site,task,session_id,False))
                    if opened["status"] != "success": return json.dumps(opened)
            page=self._active(); selectors=['input[name="search_query"]','#twotabsearchtextbox','input[name="field-keywords"]','input[name="q"]','input[type="search"]','[role="searchbox"]']
            field=next((page.locator(s).first for s in selectors if page.locator(s).count() and page.locator(s).first.is_visible()),None)
            if field: field.fill(query,timeout=self._remaining()); field.press("Enter",timeout=self._remaining())
            else:
                q=urllib.parse.quote_plus(query); target="https://www.youtube.com/results?search_query="+q if "youtube.com" in page.url else "https://www.amazon.in/s?k="+q if "amazon." in page.url else "https://www.google.com/search?q="+q
                page.goto(target,timeout=self._remaining(),wait_until="domcontentloaded")
            if not self._current(task,generation):return self._out("failed","browser_search","Discarded stale browser result.")
            return self._out("success","browser_search",f"Searched for {query}.",query=query,url=page.url,title=page.title(),tab_key=self._active_key)
        except Exception as exc:return self._failure("browser_search",exc)

    def _click_sync(self,target,task_id="",session_id=""):
        task,generation=self._prepare(session_id,task_id); expired=self._expired("browser_click")
        if expired:return expired
        self.live_status={"state":"working","message":f"Executing {target}...","task_id":task,"action":"browser_click"}
        try:
            page=self._active(); lower=target.lower(); action="browser_click"
            if "add to cart" in lower or "add to basket" in lower: selectors=['#add-to-cart-button','input[name="submit.add-to-cart"]','button:has-text("Add to Cart")']; action="add_to_cart"
            else:
                found=re.search(r"\b(first|1st|second|2nd|third|3rd)\b",lower)
                if found:
                    index={"first":0,"1st":0,"second":1,"2nd":1,"third":2,"3rd":2}[found.group(1)]; selector='ytd-video-renderer #video-title, a#video-title' if "youtube.com" in page.url else 'div[data-component-type="s-search-result"] h2 a, h2 a'
                    items=page.locator(selector)
                    if items.count()<=index:return self._out("failed",action,f"Could not find {target}.")
                    items.nth(index).click(timeout=self._remaining()); return self._out("success",action,f"Clicked {target}.",target=target,url=page.url,title=page.title(),youtube_playback="/watch" in page.url)
                selectors=[f'button:has-text("{target}")',f'a:has-text("{target}")',f'text={target}']
            for selector in selectors:
                item=page.locator(selector).first
                if item.count() and item.is_visible():
                    item.click(timeout=self._remaining())
                    if not self._current(task,generation):return self._out("failed",action,"Discarded stale browser result.")
                    return self._out("success",action,f"Clicked {target}.",target=target,url=page.url,title=page.title())
            return self._out("failed",action,f"Could not find {target} on the active tab.")
        except Exception as exc:return self._failure("browser_click",exc)

    def _current_sync(self,action="browser_current_page"):
        try:
            page=self._active(); tabs=[{"key":k,"url":p.url,"active":k==self._active_key} for k,p in self._pages.items() if not p.is_closed()]
            return self._out("success",action,"Returned active browser tab.",url=page.url,title=page.title(),tab_key=self._active_key,tabs=tabs)
        except Exception as exc:return self._failure(action,exc)

    def _read_sync(self,task_id="",session_id=""):
        self._prepare(session_id,task_id)
        try:
            page=self._active(); text=re.sub(r"\s+"," ",page.locator("body").inner_text(timeout=self._remaining()))[:800]
            return self._out("success","browser_read_page","Read active page.",url=page.url,title=page.title(),content_summary=text)
        except Exception as exc:return self._failure("browser_read_page",exc)

    def _type_sync(self,text,element="",task_id="",session_id=""):
        task,generation=self._prepare(session_id,task_id); expired=self._expired("browser_type")
        if expired:return expired
        try:
            page=self._active(); selectors=[f'input[placeholder*="{element}"]',f'textarea[placeholder*="{element}"]',f'[aria-label*="{element}"]'] if element else ['input:visible','textarea:visible','[contenteditable="true"]:visible']
            field=next((page.locator(s).first for s in selectors if page.locator(s).count() and page.locator(s).first.is_visible()),None)
            if not field:return self._out("failed","browser_type","Could not find an input on the active tab.")
            field.fill(text,timeout=self._remaining())
            if not self._current(task,generation):return self._out("failed","browser_type","Discarded stale browser result.")
            return self._out("success","browser_type","Typed text into the active tab.",url=page.url)
        except Exception as exc:return self._failure("browser_type",exc)

    def _navigate_sync(self,value,task_id="",session_id=""):
        action=value.strip().lower()
        if action not in {"back","go back","forward","go forward","reload","refresh"}:return self._open_sync(value,task_id,session_id,True)
        self._prepare(session_id,task_id)
        try:
            page=self._active(); {"back":page.go_back,"go back":page.go_back,"forward":page.go_forward,"go forward":page.go_forward,"reload":page.reload,"refresh":page.reload}[action](timeout=self._remaining()); return self._current_sync("browser_navigate")
        except Exception as exc:return self._failure("browser_navigate",exc)

    def _close_sync(self):
        try:
            if self.context:self.context.close()
            if self.browser and self.browser.is_connected():self.browser.close()
            if self.playwright:self.playwright.stop()
        except Exception:pass
        self._invalidate(); self._task_id=None; self._session_id=None; self._deadline=0; self._generation+=1
        return self._out("success","close_browser","Browser session cleanly closed.")

    async def _run(self,method,*args):return await asyncio.get_running_loop().run_in_executor(self._executor,method,*args)
    async def begin_task(self,session_id="",task_id=""):return await self._run(self._begin_sync,session_id,task_id)
    async def open_website(self,website,task_id="",session_id=""):return await self._run(self._open_sync,website,task_id,session_id,not bool(task_id))
    async def browser_search(self,query,site="",task_id="",session_id=""):return await self._run(self._search_sync,query,site,task_id,session_id)
    async def browser_click(self,target,task_id="",session_id=""):return await self._run(self._click_sync,target,task_id,session_id)
    async def browser_type(self,text,element="",task_id="",session_id=""):return await self._run(self._type_sync,text,element,task_id,session_id)
    async def browser_read_page(self,task_id="",session_id=""):return await self._run(self._read_sync,task_id,session_id)
    async def browser_current_page(self):return await self._run(self._current_sync)
    async def browser_navigate(self,value,task_id="",session_id=""):return await self._run(self._navigate_sync,value,task_id,session_id)
    async def close_browser(self):return await self._run(self._close_sync)
