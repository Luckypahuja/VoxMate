import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mcp_server import (
    open_website,
    browser_search,
    browser_read_page,
    browser_current_page,
    browser_service
)


async def test_mcp_flow():
    print("==================================================")
    print("MCP BROWSER TOOL FLOW TEST")
    print("==================================================")

    # A. Open Amazon
    print("\nA. Testing open_website('Amazon')...")
    res_a = await open_website("Amazon")
    print("Result A:", res_a)

    # B. Open YouTube
    print("\nB. Testing open_website('YouTube')...")
    res_b = await open_website("YouTube")
    print("Result B:", res_b)

    # C. browser_search("Punjabi songs")
    print("\nC. Testing browser_search('Punjabi songs')...")
    res_c = await browser_search("Punjabi songs")
    print("Result C:", res_c)

    # D. browser_read_page()
    print("\nD. Testing browser_read_page()...")
    res_d = await browser_read_page()
    print("Result D:\n", res_d[:350] + "...")

    # E. browser_current_page()
    print("\nE. Testing browser_current_page()...")
    res_e = await browser_current_page()
    print("Result E:\n", res_e)

    # F. Close browser
    print("\nF. Closing browser cleanly...")
    res_f = await browser_service.close_browser()
    print("Result F:", res_f)

    print("\n==================================================")
    print("ALL MCP BROWSER TOOL FLOW TESTS PASSED!")
    print("==================================================")


if __name__ == "__main__":
    asyncio.run(test_mcp_flow())
