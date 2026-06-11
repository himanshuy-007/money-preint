"""
YouTube API Setup Wizard.

Walks you through setting up YouTube Data API v3 for auto-uploading videos.

Usage:
    python youtube_setup.py
"""

import os
import sys

# Add project root to path
root_dir = os.path.dirname(os.path.realpath(__file__))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)


def main():
    print("=" * 70)
    print("  ⚽ MoneyPrinterTurbo — YouTube Auto-Upload Setup Wizard")
    print("=" * 70)
    print()

    # Check if client_secrets.json exists
    secrets_path = os.path.join(root_dir, "client_secrets.json")

    if os.path.isfile(secrets_path):
        print("✅ client_secrets.json found!")
        print()
    else:
        print("📋 Follow these steps to set up YouTube API access:")
        print()
        print("  Step 1: Go to Google Cloud Console")
        print("          https://console.cloud.google.com/")
        print()
        print("  Step 2: Create a new project (or select an existing one)")
        print()
        print("  Step 3: Enable the YouTube Data API v3")
        print("          → APIs & Services → Library → Search 'YouTube Data API v3'")
        print("          → Click Enable")
        print()
        print("  Step 4: Create OAuth2 Credentials")
        print("          → APIs & Services → Credentials → Create Credentials")
        print("          → OAuth Client ID → Application type: Desktop app")
        print("          → Name: MoneyPrinterTurbo")
        print("          → Download JSON")
        print()
        print("  Step 5: Rename the downloaded file to 'client_secrets.json'")
        print(f"          and place it at: {secrets_path}")
        print()
        print("  Step 6: Configure OAuth Consent Screen")
        print("          → OAuth consent screen → External → Add test users")
        print("          → Add your Gmail address as a test user")
        print()

        input("Press ENTER after you've placed client_secrets.json... ")

        if not os.path.isfile(secrets_path):
            print("❌ client_secrets.json still not found. Please try again.")
            return 1

        print("✅ client_secrets.json found!")
        print()

    # Now authenticate
    print("🔐 Starting YouTube authentication...")
    print("   A browser window will open for you to authorize access.")
    print()

    try:
        from app.services.youtube_upload import authenticate, get_channel_info

        success = authenticate()

        if success:
            print()
            print("✅ YouTube authentication successful!")
            print()

            # Show channel info
            try:
                info = get_channel_info()
                if info:
                    print(f"  📺 Channel: {info.get('title', 'Unknown')}")
                    print(f"  👥 Subscribers: {info.get('subscribers', '0')}")
                    print(f"  👁️  Total Views: {info.get('total_views', '0')}")
                    print(f"  🎬 Videos: {info.get('video_count', '0')}")
                    print()
            except Exception as e:
                print(f"  ⚠️ Could not fetch channel info: {e}")
                print()

            print("🎉 Setup complete! You can now auto-upload videos.")
            print()
            print("Usage:")
            print("  python generate_fifa_videos.py --category player_stories --upload")
            print("  python auto_generate.py --once --upload")
            return 0
        else:
            print("❌ Authentication failed. Please try again.")
            return 1

    except Exception as e:
        print(f"❌ Error: {e}")
        print()
        print("If you're on Google Colab, make sure to run:")
        print("  !pip install google-auth-oauthlib google-auth-httplib2 google-api-python-client")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
