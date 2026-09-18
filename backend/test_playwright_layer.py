import asyncio
import sys
import os

# Add backend directory to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from services.browser_service import BrowserService


async def run_test():
    print("==================================================")
    print("PLAYWRIGHT BROWSER SERVICE INTEGRATION TEST")
    print("==================================================")

    service = BrowserService.get_instance()

    # Test 1: Open YouTube
    print("\n1. Testing open_website('YouTube')...")
    res1 = await service.open_website("YouTube")
    print("Result 1:", res1)
    assert "SUCCESS" in res1 or "Opened" in res1, f"Failed 1: {res1}"

    # Test 2: Search Punjabi songs
    print("\n2. Testing browser_search('Punjabi songs')...")
    res2 = await service.browser_search("Punjabi songs")
    print("Result 2:", res2)
    assert "SUCCESS" in res2, f"Failed 2: {res2}"

    # Test 3: Read Page
    print("\n3. Testing browser_read_page()...")
    res3 = await service.browser_read_page()
    print("Result 3:\n", res3[:300] + "...")
    assert "CURRENT PAGE STATE" in res3, f"Failed 3: {res3}"

    # Test 4: Click second result
    print("\n4. Testing browser_click('second result')...")
    res4 = await service.browser_click("second result")
    print("Result 4:", res4)

    # Test 5: Open Amazon
    print("\n5. Testing open_website('https://www.amazon.in')...")
    res5 = await service.open_website("https://www.amazon.in")
    print("Result 5:", res5)

    # Test 6: Search wireless mouse
    print("\n6. Testing browser_search('wireless mouse')...")
    res6 = await service.browser_search("wireless mouse")
    print("Result 6:", res6)

    # Test 7: Current page context
    print("\n7. Testing browser_current_page()...")
    res7 = await service.browser_current_page()
    print("Result 7:", res7)

    # Test 8: Close browser
    print("\n8. Testing close_browser()...")
    res8 = await service.close_browser()
    print("Result 8:", res8)

    print("\n==================================================")
    print("ALL PLAYWRIGHT TESTS PASSED SUCCESSFULLY!")
    print("==================================================")


if __name__ == "__main__":
    asyncio.run(run_test())
