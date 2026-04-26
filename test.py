import requests
import time

BASE = "http://localhost:8000"

def test(name, url):
    print(f"\nTesting: {name}")
    print(f"URL: {url}")
    try:
        r = requests.get(url, timeout=10)
        if r.status_code == 200:
            print(f"✓ Success ({r.status_code})")
            return True
        else:
            print(f"✗ Failed ({r.status_code})")
            return False
    except requests.ConnectionError:
        print("✗ Connection failed - is server running?")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

def main():
    print("=" * 50)
    print("Stock Dashboard API Tests")
    print("=" * 50)
    print("\nMake sure server is running: python app.py")
    time.sleep(1)
    
    tests = [
        ("Companies List", f"{BASE}/companies"),
        ("Stock Data - RELIANCE", f"{BASE}/stock/RELIANCE?days=30"),
        ("Summary - TCS", f"{BASE}/summary/TCS"),
        ("Compare INFY vs TCS", f"{BASE}/compare?stock1=INFY&stock2=TCS&days=90"),
        ("Market Insights", f"{BASE}/insights?days=30"),
        ("Technical Analysis - RELIANCE", f"{BASE}/technical/RELIANCE"),
    ]
    
    results = []
    for name, url in tests:
        success = test(name, url)
        results.append(success)
        time.sleep(0.5)
    
    print("\n" + "=" * 50)
    print("Results")
    print("=" * 50)
    passed = sum(results)
    total = len(results)
    print(f"\nPassed: {passed}/{total}")
    
    if passed == total:
        print("\n✓ All tests passed!")
    else:
        print("\n✗ Some tests failed")
    
    print("\nAPI Docs: http://localhost:8000/docs")
    print("=" * 50)

if __name__ == "__main__":
    main()
