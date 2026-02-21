#!/usr/bin/env python3
"""
Test script to verify credential masking works correctly
"""

import os
import re
from dotenv import load_dotenv

def mask_credentials(url: str) -> str:
    """Mask credentials in URLs for safe logging"""
    if not url or "@" not in url:
        return url

    # Match pattern: protocol://user:password@host
    pattern = r'(https?://)([^:]+):([^@]+)@(.+)'
    match = re.match(pattern, url)

    if match:
        protocol, user, password, host = match.groups()
        return f"{protocol}{user}:***@{host}"

    return url

def test_credential_masking():
    """Test the credential masking function"""

    print("=" * 70)
    print("Credential Masking Test")
    print("=" * 70)
    print()

    # Load ES_SERVER from environment
    load_dotenv()
    es_server = os.getenv('ES_SERVER')

    if not es_server:
        print("❌ ES_SERVER not set in environment")
        print()
        print("Please set ES_SERVER in your .env file:")
        print('  ES_SERVER=https://user:password@your-host.com')
        print()
        return False

    print("✅ ES_SERVER found in environment")
    print()

    # Test 1: Original URL (showing what NOT to do)
    print("Test 1: INSECURE - Original URL (DON'T LOG THIS)")
    print("-" * 70)
    print(f"⚠️  EXPOSED: {es_server}")
    print()

    # Test 2: Masked URL (showing what TO do)
    print("Test 2: SECURE - Masked URL (SAFE TO LOG)")
    print("-" * 70)
    masked = mask_credentials(es_server)
    print(f"✅ MASKED: {masked}")
    print()

    # Test 3: Verify password is hidden
    print("Test 3: Verification")
    print("-" * 70)

    # Check if password is actually masked
    if ":" in es_server and "@" in es_server:
        # Extract original password
        pattern = r'https?://[^:]+:([^@]+)@'
        match = re.search(pattern, es_server)
        if match:
            original_password = match.group(1)

            # Check if password appears in masked version
            if original_password in masked:
                print(f"❌ FAIL: Password still visible in masked URL!")
                print(f"   Password found: {original_password}")
                return False
            else:
                print(f"✅ PASS: Password successfully hidden")
                print(f"   Original password length: {len(original_password)} characters")
                print(f"   Masked version shows: ***")

    # Check if username is still visible
    if "://" in es_server and "@" in es_server:
        pattern = r'https?://([^:]+):'
        match = re.search(pattern, es_server)
        if match:
            username = match.group(1)
            if username in masked:
                print(f"✅ PASS: Username still visible for debugging: {username}")
            else:
                print(f"⚠️  WARNING: Username was also masked (may be okay)")

    # Check if host is still visible
    if "@" in es_server:
        pattern = r'@(.+)$'
        match = re.search(pattern, es_server)
        if match:
            host = match.group(1)
            if host in masked:
                print(f"✅ PASS: Host still visible for debugging: {host[:50]}...")
            else:
                print(f"❌ FAIL: Host was also masked!")
                return False

    print()

    # Test 4: Additional test cases
    print("Test 4: Additional Test Cases")
    print("-" * 70)

    test_cases = [
        ("https://user:pass123@example.com", "https://user:***@example.com"),
        ("https://example.com", "https://example.com"),
        ("http://admin:secret@localhost:9200", "http://admin:***@localhost:9200"),
        (None, None),
        ("", ""),
    ]

    all_passed = True
    for original, expected in test_cases:
        result = mask_credentials(original)
        status = "✅" if result == expected else "❌"
        print(f"{status} Input: {original}")
        print(f"   Expected: {expected}")
        print(f"   Got:      {result}")
        if result != expected:
            all_passed = False
        print()

    print("=" * 70)
    if all_passed:
        print("✅ ALL TESTS PASSED - Credential masking is working correctly!")
    else:
        print("❌ SOME TESTS FAILED - Please check the implementation")
    print("=" * 70)
    print()

    print("Summary:")
    print("  • Passwords are masked with '***'")
    print("  • Usernames remain visible (for debugging)")
    print("  • Hostnames remain visible (for troubleshooting)")
    print("  • Safe to share masked URLs in logs/screenshots")
    print()

    return all_passed

if __name__ == "__main__":
    test_credential_masking()
