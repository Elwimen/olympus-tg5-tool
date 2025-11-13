#!/usr/bin/env python3
"""
Test script to check if the A-GPS server is still accessible
"""

import requests

def test_agps_server():
    """Test if the A-GPS server responds"""

    # XML request from the app
    xml_request = """<?xml version="1.0" encoding="UTF-8"?>
<agps_req>
<revision>0001</revision>
<mac_address>00:00:00:00:00:00</mac_address>
<application>OLYMPUS Image Track</application>
<version>0100</version>
<os>Android</os>
<hardware>
<chip_id>MTK</chip_id>
<serial>000000000000</serial>
</hardware>
<period>
<days>001C</days>
</period>
</agps_req>"""

    url = "https://agps.ibonthenet.com/agps/pcinterface/agpsDataDownloadUrlRequest/doRequestUrl/"

    print(f"Testing A-GPS server: {url}")
    print("Sending request...")

    try:
        response = requests.post(
            url,
            data=xml_request,
            headers={'Content-Type': 'application/xml'},
            timeout=10
        )

        print(f"Status Code: {response.status_code}")
        print(f"Response Headers: {dict(response.headers)}")
        print(f"Response Body:\n{response.text}")

        if response.status_code == 200:
            # Try to extract URL
            if '<url>' in response.text and '</url>' in response.text:
                start = response.text.index('<url>') + 5
                end = response.text.index('</url>')
                download_url = response.text[start:end]
                print(f"\nExtracted download URL: {download_url}")
                return True
            else:
                print("\nWARNING: Response doesn't contain <url> tag")
                return False
        else:
            print("\nERROR: Server returned non-200 status code")
            return False

    except requests.exceptions.Timeout:
        print("ERROR: Request timed out - server may be down")
        return False
    except requests.exceptions.ConnectionError as e:
        print(f"ERROR: Connection failed - {e}")
        return False
    except Exception as e:
        print(f"ERROR: Unexpected error - {e}")
        return False

if __name__ == "__main__":
    success = test_agps_server()
    exit(0 if success else 1)
