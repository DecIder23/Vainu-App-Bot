# main.py
from functions import *
import time


def main():
    driver = start_browser()
    login_successful = False
    
    try:
        # Step 1: Try smart login (cookies first, then credentials)
        print("🚀 Attempting automatic login...")
        login_successful = smart_login(driver)
        
        # Step 2: If automatic login fails, prompt for manual login
        if not login_successful:
            print("\n❌ Automatic login failed!")
            
            # Ask user if they want to try manual login
            print("\nOptions:")
            print("1. Try manual login")
            print("2. Exit")
            
            while True:
                choice = input("Enter your choice (1 or 2): ").strip()
                
                if choice == "1":
                    # Manual login process
                    manual_login_prompt()
                    
                    # Verify manual login worked
                    if verify_manual_login(driver):
                        login_successful = True
                        break
                    else:
                        # Give user another chance
                        retry = input("\nManual login verification failed. Try again? (y/n): ").strip().lower()
                        if retry not in ['y', 'yes']:
                            break
                        
                elif choice == "2":
                    print("Exiting...")
                    driver.quit()
                    return
                else:
                    print("Invalid choice. Please enter 1 or 2.")
        
        # Step 3: If login successful, automatically process all lists
        if login_successful:
            print("\n" + "="*50)
            print("🎉 LOGIN SUCCESSFUL!")
            print("="*50)
            
            # Import list_names from config
            try:
                from config import list_names
                print(f"📋 Found {len(list_names)} lists in config:")
                for i, name in enumerate(list_names, 1):
                    print(f"   {i}. {name}")
                
                if list_names:
                    print(f"\n🚀 Starting automatic processing of all {len(list_names)} lists...")
                    print("=" * 50)
                    
                    # Automatically process all lists
                    successful, failed = process_all_lists(driver, list_names)
                    
                    # Final summary
                    print("\n" + "="*50)
                    print("🏁 FINAL RESULTS")
                    print("="*50)
                    print(f"✅ Successfully processed lists")
                    
                    if successful:
                        print(f"\n🎉 SUCCESS - These lists were processed:")
                        
                    
                    print("="*50)
                    print("🤖 All lists processing completed!")
                    
                else:
                    print("❌ No lists found in config to process!")
                    
            except ImportError:
                print("⚠️ Could not import list_names from config")
            
            # Wait for user to close or auto-close after 2 minutes
            import threading
            print("\n📱 Processing complete. Press ENTER to close the bot, or wait 2 minutes to auto-close.")
            def wait_input():
                try:
                    input()
                except Exception:
                    pass
            t = threading.Thread(target=wait_input)
            t.daemon = True
            t.start()
            t.join(120)
            print("Closing browser...")
            
        else:
            print("\n❌ Could not establish a logged-in session.")
            print("Bot cannot continue without being logged in.")
            
    except KeyboardInterrupt:
        print("\n\n🛑 Process interrupted by user.")
    except Exception as e:
        print(f"\n❌ Unexpected error in main: {e}")
        import traceback
        traceback.print_exc()
    

if __name__ == "__main__":
    main()