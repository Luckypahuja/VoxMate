import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mcp_server import (
    open_application,
    open_website,
    browser_search,
    browser_click,
    browser_read_page,
    browser_current_page,
    browser_service
)


async def run_suite():
    print("==================================================")
    print("VOXMATE FINAL INTEGRATION & REGRESSION SUITE")
    print("==================================================")

    # ----------------------------------------------------
    # 1. WINDOWS APPLICATION DISCOVERY TESTS
    # ----------------------------------------------------
    print("\n--- 1. TESTING WINDOWS APP DISCOVERY ---")
    apps_to_test = ["Calculator", "Task Manager", "File Explorer", "NonExistentApp12345"]
    for app in apps_to_test:
        res_raw = await open_application(app)
        res = json.loads(res_raw)
        print(f"open_application('{app}'):", res)
        if app == "NonExistentApp12345":
            assert res.get("status") == "failed", f"Expected failed status for missing app, got: {res}"
            print(" -> Correctly returned structured failure for non-existent app.")
        else:
            assert res.get("status") == "success", f"Expected success status for {app}, got: {res}"

    # ----------------------------------------------------
    # 2. AMAZON SHOPPING WORKFLOW & ADD-TO-CART TEST
    # ----------------------------------------------------
    print("\n--- 2. TESTING AMAZON WORKFLOW & ADD-TO-CART ---")
    res_amz = json.loads(await open_website("Amazon"))
    print("Open Amazon:", res_amz)
    assert res_amz.get("status") == "success"

    res_search_amz = json.loads(await browser_search("Campus shoes"))
    print("Search Campus shoes:", res_search_amz)
    assert res_search_amz.get("status") == "success"

    res_click_product = json.loads(await browser_click("first result"))
    print("Click First Product:", res_click_product)
    assert res_click_product.get("status") == "success"

    res_add_cart = json.loads(await browser_click("add to cart"))
    print("Add to Cart Result:", res_add_cart)
    assert res_add_cart.get("action") == "add_to_cart"

    # ----------------------------------------------------
    # 3. YOUTUBE MUSIC WORKFLOW TEST
    # ----------------------------------------------------
    print("\n--- 3. TESTING YOUTUBE MUSIC WORKFLOW ---")
    res_yt = json.loads(await open_website("YouTube"))
    print("Open YouTube:", res_yt)
    assert res_yt.get("status") == "success"

    res_yt_search = json.loads(await browser_search("Punjabi songs"))
    print("Search Punjabi songs:", res_yt_search)
    assert res_yt_search.get("status") == "success"

    res_yt_read = json.loads(await browser_read_page())
    print("Read YouTube Page:", res_yt_read.get("content_summary")[:200] + "...")
    assert res_yt_read.get("status") == "success"

    res_yt_click = json.loads(await browser_click("second result"))
    print("Click Second Video:", res_yt_click)
    assert res_yt_click.get("status") == "success"
    assert res_yt_click.get("youtube_playback") is True

    # ----------------------------------------------------
    # 4. TARGET CLOSING AUTO-RECOVERY TEST
    # ----------------------------------------------------
    print("\n--- 4. TESTING TARGET CLOSURE AUTO-RECOVERY ---")
    # Simulate target page close inside executor thread
    def _close_page_sync():
        if browser_service.page:
            browser_service.page.close()
    await asyncio.get_running_loop().run_in_executor(browser_service._executor, _close_page_sync)
    print("Simulated target page close on executor thread.")

    # Execute next command and verify auto-recovery
    res_recover = json.loads(await browser_current_page())
    print("Current page post-recovery:", res_recover)
    assert res_recover.get("status") == "success"
    print(" -> Auto-recovery from closed target page verified!")

    # ----------------------------------------------------
    # 5. BROWSER CLEANUP TEST
    # ----------------------------------------------------
    print("\n--- 5. TESTING BROWSER CLEANUP ---")
    res_clean = json.loads(await browser_service.close_browser())
    print("Close browser:", res_clean)
    assert res_clean.get("status") == "success"

    print("\n==================================================")
    print("ALL VOXMATE SUITE TESTS PASSED 100% SUCCESSFULLY!")
    print("==================================================")


if __name__ == "__main__":
    asyncio.run(run_suite())
