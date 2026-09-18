import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from services.browser_service import BrowserService


async def test_standalone():
    print("==================================================")
    print("STANDALONE BROWSER SERVICE DIAGNOSTIC TEST")
    print("==================================================")

    service = BrowserService.get_instance()

    print("\n1. Starting BrowserService & opening Amazon.in...")
    res = await service.open_website("https://www.amazon.in/")
    print("open_website result:", res)

    assert "SUCCESS" in res, f"Expected SUCCESS in result, got: {res}"

    print("\n2. Getting current page status...")
    status = await service.browser_current_page()
    print("current_page result:\n", status)

    print("\n3. Closing browser cleanly...")
    close_res = await service.close_browser()
    print("close_browser result:", close_res)

    print("\n==================================================")
    print("STANDALONE DIAGNOSTIC TEST PASSED!")
    print("==================================================")


if __name__ == "__main__":
    asyncio.run(test_standalone())
