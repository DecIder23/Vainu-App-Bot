# functions.py
from config import *
import json
import time
import csv
import re
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.common.exceptions import NoSuchElementException


def start_browser():
    """Try local ChromeDriver first, if fails use WebDriverManager."""
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")

    try:
        print("Trying local ChromeDriver...")
        driver = webdriver.Chrome(service=Service(LOCAL_CHROMEDRIVER_PATH), options=options)
        print("✅ Local ChromeDriver started successfully.")
    except Exception as e:
        print(f"❌ Local ChromeDriver failed: {e}")
        print("➡️ Falling back to WebDriverManager...")
        driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
        print("✅ WebDriverManager installed ChromeDriver successfully.")

    driver.get(URL)
    print(f"Opened website: {URL}")
    return driver

def manual_login_prompt():
    """Prompt user to login manually and wait for confirmation."""
    print("\n" + "="*50)
    print("🔴 AUTOMATIC LOGIN FAILED")
    print("="*50)
    print("Please login manually in the browser window.")
    print("After logging in successfully:")
    print("1. Navigate to your profile/dashboard")
    print("2. Make sure you can see the 'contacts' button")
    print("3. Come back here and press ENTER to continue")
    print("="*50)
    
    input("Press ENTER after you have logged in manually...")
    
    return True

def verify_manual_login(driver):
    """Verify that manual login was successful and navigate to contacts."""
    try:
        print("\n🔍 Verifying manual login...")
        
        # Check if user is logged in
        if is_user_logged_in(driver):
            print("✅ Manual login verified!")
            
            # Save the session for next time
            save_storage_and_cookies(driver)
            
            # Try to navigate to profile and click contacts
            try:
                print("📍 Navigating to profile page...")
                driver.get(PROFILE_URL)
                time.sleep(3)
                
                wait = WebDriverWait(driver, 10)
                contacts_btn = wait.until(EC.element_to_be_clickable((
                    By.XPATH,
                    '//button[contains(text(), "contacts")]'
                )))
                contacts_btn.click()
                print("✅ Successfully clicked contacts button.")
                return True
                
            except Exception as e:
                print(f"⚠️ Could not find contacts button: {e}")
                print("You may need to navigate manually to the contacts section.")
                return True  # Still consider it successful since user is logged in
                
        else:
            print("❌ Manual login verification failed. User doesn't appear to be logged in.")
            return False
            
    except Exception as e:
        print(f"❌ Error verifying manual login: {e}")
        return False

def is_user_logged_in(driver):
    """Check if user is logged in by looking for login indicators."""
    try:
        wait = WebDriverWait(driver, 5)
        
        # Method 1: Check if we're redirected to a dashboard/profile page
        current_url = driver.current_url
        if 'login' not in current_url.lower() and ('dashboard' in current_url.lower() or 'profile' in current_url.lower()):
            return True
        
        # Method 2: Look for elements that only appear when logged in
        try:
            # Look for logout button, user menu, or profile elements
            logged_in_indicators = [
                '//button[contains(text(), "Logout") or contains(text(), "Sign out")]',
                '//a[contains(text(), "Profile") or contains(text(), "My Account")]',
                '//div[@class="user-menu" or @class="profile-menu"]',
                '//button[contains(text(), "contacts")]',  # Based on your existing code
                # Add more selectors specific to your website
            ]
            
            for selector in logged_in_indicators:
                try:
                    element = wait.until(EC.presence_of_element_located((By.XPATH, selector)))
                    if element:
                        print("✅ User is logged in (found logged-in indicator)")
                        return True
                except:
                    continue
        except:
            pass
        
        # Method 3: Check for login form elements (if present, user is NOT logged in)
        try:
            login_indicators = [
                '//input[@type="email" or @name="email" or @placeholder="Email"]',
                '//input[@type="password" or @name="password" or @placeholder="Password"]',
                '//button[contains(text(), "Log in") or contains(text(), "Login") or contains(text(), "Sign in")]'
            ]
            
            for selector in login_indicators:
                try:
                    element = driver.find_element(By.XPATH, selector)
                    if element.is_displayed():
                        print("⚠️ User is NOT logged in (found login form)")
                        return False
                except:
                    continue
        except:
            pass
        
        print("🤔 Login status unclear, assuming not logged in")
        return False
        
    except Exception as e:
        print(f"❌ Error checking login status: {e}")
        return False


def save_storage_and_cookies(driver):
    """Save cookies and storage to file after login."""
    try:
        cookies = driver.get_cookies()
        
        # Save localStorage
        local_storage = driver.execute_script("return {...localStorage};")
        
        # Save sessionStorage  
        session_storage = driver.execute_script("return {...sessionStorage};")
        
        with open(COOKIES_FILE, "w") as f:
            json.dump({
                "cookies": cookies,
                "localStorage": local_storage,
                "sessionStorage": session_storage
            }, f, indent=2)
        print("✅ Cookies + storage saved.")
        return True
    except Exception as e:
        print(f"❌ Error saving cookies/storage: {e}")
        return False


def load_storage_and_cookies(driver):
    """Load cookies and storage from file if available."""
    try:
        with open(COOKIES_FILE, "r") as f:
            data = json.load(f)

        # Must navigate to the domain before adding cookies
        print("📍 Navigating to domain before loading cookies...")
        driver.get(URL)
        time.sleep(2)  # Wait for page to load

        # Restore cookies
        cookies_loaded = 0
        for cookie in data.get("cookies", []):
            try:
                # Clean up cookie attributes that might cause issues
                cookie_clean = {}
                for key, value in cookie.items():
                    if key in ['name', 'value', 'domain', 'path', 'secure', 'httpOnly', 'expiry']:
                        cookie_clean[key] = value
                
                # Fix sameSite attribute
                if 'sameSite' in cookie:
                    if cookie['sameSite'] not in ['Strict', 'Lax', 'None']:
                        cookie_clean['sameSite'] = 'Lax'
                    else:
                        cookie_clean['sameSite'] = cookie['sameSite']
                
                driver.add_cookie(cookie_clean)
                cookies_loaded += 1
            except Exception as e:
                print(f"⚠️ Failed to load cookie {cookie.get('name', 'unknown')}: {e}")
                continue

        print(f"✅ Loaded {cookies_loaded} cookies")

        # Restore localStorage
        local_storage_loaded = 0
        for key, value in data.get("localStorage", {}).items():
            try:
                # Escape quotes in the value
                escaped_value = str(value).replace("'", "\\'").replace('"', '\\"')
                driver.execute_script(f"localStorage.setItem('{key}', '{escaped_value}');")
                local_storage_loaded += 1
            except Exception as e:
                print(f"⚠️ Failed to load localStorage item {key}: {e}")
                continue

        print(f"✅ Loaded {local_storage_loaded} localStorage items")

        # Restore sessionStorage
        session_storage_loaded = 0
        for key, value in data.get("sessionStorage", {}).items():
            try:
                escaped_value = str(value).replace("'", "\\'").replace('"', '\\"')
                driver.execute_script(f"sessionStorage.setItem('{key}', '{escaped_value}');")
                session_storage_loaded += 1
            except Exception as e:
                print(f"⚠️ Failed to load sessionStorage item {key}: {e}")
                continue

        print(f"✅ Loaded {session_storage_loaded} sessionStorage items")

        # Refresh page to apply cookies/storage
        print("🔄 Refreshing page to apply cookies and storage...")
        driver.refresh()
        time.sleep(3)  # Wait for page to load after refresh

        return True

    except FileNotFoundError:
        print("⚠️ No cookies/storage file found. Need to login manually.")
        return False
    except Exception as e:
        print(f"❌ Error loading cookies/storage: {e}")
        return False


def login_with_credentials(driver):
    """Perform login using credentials."""
    wait = WebDriverWait(driver, 15)
    try:
        print("🔐 Logging in with credentials...")
        
        # Email input
        email_input = wait.until(EC.element_to_be_clickable((
            By.XPATH,
            '//*[@id="root"]/div/div[1]/form/div[1]/div//input | '
            '//input[@name="email" or @placeholder="Email" or @type="email"]'
        )))
        email_input.clear()
        email_input.send_keys(USERNAME)

        # Password input
        password_input = wait.until(EC.element_to_be_clickable((
            By.XPATH,
            '//*[@id="root"]/div/div[1]/form/div[2]/div//input | '
            '//input[@name="password" or @placeholder="Password" or @type="password"]'
        )))
        password_input.clear()
        password_input.send_keys(PASSWORD)

        # Click login button
        login_button = wait.until(EC.element_to_be_clickable((
            By.XPATH,
            '//*[@id="root"]/div/div[1]/form/button | '
            '//button[contains(text(), "Log in") or @type="submit"]'
        )))
        login_button.click()
        print("✅ Login button clicked.")

        # Wait for navigation after login
        time.sleep(5)
        
        # Verify login was successful
        if is_user_logged_in(driver):
            print("✅ Login successful!")
            save_storage_and_cookies(driver)
            return True
        else:
            print("❌ Login failed - user not logged in after credential submission")
            return False

    except Exception as e:
        print(f"❌ Login with credentials failed: {e}")
        return False


def smart_login(driver):
    """Smart login: try cookies first, fallback to credentials if needed."""
    print("🚀 Starting smart login process...")
    
    # Step 1: Try to load cookies and check if logged in
    cookies_loaded = load_storage_and_cookies(driver)
    
    if cookies_loaded:
        print("🍪 Cookies loaded, checking login status...")
        time.sleep(3)  # Wait for page to process cookies
        
        if is_user_logged_in(driver):
            print("✅ Successfully logged in using cookies!")
            return True
        else:
            print("⚠️ Cookies didn't work, falling back to credential login...")
    
    # Step 2: Fallback to credential login
    # Navigate to login page if not already there
    if 'login' not in driver.current_url.lower():
        driver.get(URL)
        time.sleep(2)
    
    success = login_with_credentials(driver)
    
    return success


# Legacy function for backward compatibility
def login(driver):
    """Legacy login function - now uses smart_login."""
    return smart_login(driver)


def navigate_to_profile_section(driver):
    """Navigate to profile section after login."""
    try:
        print("📍 Navigating to profile section...")
        driver.get(PROFILE_URL)
        time.sleep(3)
        print("✅ Navigated to profile section")
        return True
    except Exception as e:
        print(f"❌ Failed to navigate to profile section: {e}")
        return False

def open_search_ui(driver, timeout=15):
    """Robustly open the list search modal, handling multiple button flows."""
    wait = WebDriverWait(driver, timeout)

    try:
        # Step A: Direct search button (sometimes already visible)
        try:
            search_btn = wait.until(EC.element_to_be_clickable((
                By.XPATH, '//*[@id="scroll-container"]//ul/div/button'
            )))
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", search_btn)
            driver.execute_script("arguments[0].click();", search_btn)
            print("✅ Opened search UI directly.")
            return True
        except:
            print("⚠️ Direct search button not visible, trying 'My Lists' flow...")

        # Step B: Click "My Lists"
        my_lists_btn = wait.until(EC.element_to_be_clickable((
            By.XPATH, '//*[@id="scroll-container"]/div/div[1]/div/div[1]/button'
        )))
        driver.execute_script("arguments[0].click();", my_lists_btn)
        time.sleep(0.5)

        # Step C: Click "More" button (if exists)
        try:
            more_btn = wait.until(EC.element_to_be_clickable((
                By.XPATH, '//*[@id="scroll-container"]/div/div[1]/div/div[1]/div/div/button'
            )))
            driver.execute_script("arguments[0].click();", more_btn)
            time.sleep(0.5)
        except:
            print("⚠️ No 'More' button found, continuing...")

        # Step D: Now click the search button inside dropdown
        dropdown_btn = wait.until(EC.element_to_be_clickable((
            By.XPATH, '//*[@id="scroll-container"]/div/div[1]/div/div[1]/div/div/div/ul/div/button'
        )))
        driver.execute_script("arguments[0].click();", dropdown_btn)
        print("✅ Opened search UI via My Lists → More → Search flow.")

        # Wait for modal to appear
        for p in [7, 8, 9, 10, 11, 12]:
            try:
                wait.until(EC.visibility_of_element_located((
                    By.XPATH, f'/html/body/div[{p}]/div[3]'
                )))
                return True
            except:
                continue
        print("⚠️ Search modal did not appear.")
        return False

    except Exception as e:
        print(f"❌ Failed to open search UI: {e}")
        return False


def click_search_button(driver):
    """Click the button that shows the search box with multiple strategies."""
    try:
        wait = WebDriverWait(driver, 15)
        
        # Multiple selectors to try for the search button
        search_button_selectors = [
            '//*[@id="scroll-container"]/div/div[1]/div/div[1]/div/div/div/ul/div/button',  # Original
            '//div[@id="scroll-container"]//button',  # More generic
            '//ul/div/button',  # Even more generic
            '//button[contains(@class, "search")]',  # By class containing search
            '(//button)[last()]',  # Last button on page
        ]
        
        clicked = False
        for i, selector in enumerate(search_button_selectors, 1):
            try:
                print(f"🔍 Trying search button selector {i}: {selector[:50]}...")
                
                # Wait for element to be present
                search_button = wait.until(EC.presence_of_element_located((By.XPATH, selector)))
                
                # Scroll to element if needed
                driver.execute_script("arguments[0].scrollIntoView(true);", search_button)
                time.sleep(1)
                
                # Try different click methods
                click_methods = [
                    ("Regular Click", lambda: search_button.click()),
                    ("JavaScript Click", lambda: driver.execute_script("arguments[0].click();", search_button)),
                    ("Action Click", lambda: ActionChains(driver).move_to_element(search_button).click().perform()),
                ]
                
                for method_name, click_method in click_methods:
                    try:
                        print(f"   Trying {method_name}...")
                        click_method()
                        
                        # Wait and check if search input appeared
                        time.sleep(2)
                        
                        # Verify if search input field is now visible
                        search_inputs = [
                            '//*[@id="«rt9»"]',
                            '//input[contains(@placeholder, "search") or contains(@placeholder, "Search")]',
                            '//input[@type="text"]',
                        ]
                        
                        search_input_found = False
                        for input_selector in search_inputs:
                            try:
                                search_input = driver.find_element(By.XPATH, input_selector)
                                if search_input.is_displayed():
                                    print(f"✅ Search input field is now visible! ({method_name} worked)")
                                    search_input_found = True
                                    clicked = True
                                    break
                            except:
                                continue
                        
                        if search_input_found:
                            break
                            
                    except Exception as e:
                        print(f"   ❌ {method_name} failed: {str(e)[:50]}")
                        continue
                
                if clicked:
                    break
                    
            except Exception as e:
                print(f"❌ Selector {i} failed: {str(e)[:100]}")
                continue
        
        if not clicked:
            print("❌ Failed to click search button with all methods")
            print("🔍 Let's see what elements are available...")
            
            # Debug: Show available buttons
            try:
                buttons = driver.find_elements(By.XPATH, "//button")
                print(f"Found {len(buttons)} buttons on page:")
                for i, btn in enumerate(buttons[:10]):  # Show first 10 buttons
                    try:
                        text = btn.text[:30] if btn.text else "No text"
                        visible = "visible" if btn.is_displayed() else "hidden"
                        print(f"   {i+1}. {text} ({visible})")
                    except:
                        print(f"   {i+1}. Button error")
            except Exception as e:
                print(f"Debug failed: {e}")
        
        return clicked
        
    except Exception as e:
        print(f"❌ Failed to click search button: {e}")
        return False


def reset_ui_state(driver, timeout=15):
    """Ensure the UI is reset back to Profile/Lists page before next list."""
    wait = WebDriverWait(driver, timeout)

    try:
        # Close any open modals (search, filter, etc.)
        for p in range(7, 13):
            try:
                close_btn = driver.find_element(By.XPATH, f"/html/body/div[{p}]//button[@aria-label='Close']")
                if close_btn.is_displayed():
                    driver.execute_script("arguments[0].click();", close_btn)
                    print("✅ Closed leftover modal.")
                    time.sleep(1)
            except:
                continue

        # Navigate back to profile section
        if not navigate_to_profile_section(driver):
            print("⚠️ Could not navigate to profile section, retrying...")
            time.sleep(1)
            navigate_to_profile_section(driver)

        print("🔄 UI reset to profile/lists page.")
        return True

    except Exception as e:
        print(f"❌ Failed to reset UI: {e}")
        return False


def search_and_select_list(driver, list_name, timeout=15):
    """Type list_name in search box, then click exact match or first result."""
    wait = WebDriverWait(driver, timeout)

    # Find the input field inside the modal
    search_input = None
    for p in [7, 8, 9, 10, 11, 12]:
        try:
            search_input = wait.until(EC.visibility_of_element_located((
                By.XPATH, f"/html/body/div[{p}]//input"
            )))
            break
        except:
            continue
    if not search_input:
        print("❌ Could not locate search input field.")
        return False

    # Clear + type + Enter
    search_input.clear()
    search_input.send_keys(list_name)
    time.sleep(0.2)
    search_input.send_keys(Keys.ENTER)
    print(f"🔎 Searched for '{list_name}'")

    # Wait for results to load
    time.sleep(1.5)

    # Candidate selectors
    result_candidates = [
        '/html/body/div[8]/div[3]/div/div[2]/div/div[2]/div/table/tbody/tr[1]/td[2]/p',
        f"//div[normalize-space()='{list_name}']",
        f"//td[normalize-space()='{list_name}']",
        f"//a[.//div[normalize-space()='{list_name}']]",
        "//table//tbody//tr[1]",
        "(//tr)[1]",
        "(//a[contains(@href, '/profiles/')])[1]",
        "(//div[contains(@class, 'MuiListItemButton-root')])[1]",
    ]

    for sel in result_candidates:
        try:
            elems = driver.find_elements(By.XPATH, sel)
            elems = [e for e in elems if e.is_displayed()]
            if not elems:
                continue
            elem = elems[0]

            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", elem)
            try:
                elem.click()
            except:
                driver.execute_script("arguments[0].click();", elem)
            print(f"✅ Selected list '{list_name}'")
            return True
        except:
            continue

    print(f"❌ Could not select any result for '{list_name}'")
    return False

def click_search_button(driver, timeout=15):
    """Open the 'My lists' search UI with robust waits."""
    wait = WebDriverWait(driver, timeout)

    # Click "My lists" button
    my_lists_btn = wait.until(EC.element_to_be_clickable((
        By.XPATH, '//*[@id="scroll-container"]/div/div[1]/div/div[1]/button'
    )))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", my_lists_btn)
    driver.execute_script("arguments[0].click();", my_lists_btn)

    # Click the dropdown/search button that opens the search modal
    dropdown_btn = wait.until(EC.element_to_be_clickable((
        By.XPATH, '//*[@id="scroll-container"]/div/div[1]/div/div[1]/div/div/div/ul/div/button'
    )))
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", dropdown_btn)
    driver.execute_script("arguments[0].click();", dropdown_btn)

    # Wait for the portal/modal to appear (any of the known portal indices)
    portals = [7, 8, 9, 10, 11, 12]
    for p in portals:
        try:
            wait.until(EC.visibility_of_element_located((
                By.XPATH, f'/html/body/div[{p}]/div[3]'
            )))
            return True
        except:
            continue

    print("⚠️ Search modal did not appear.")
    return False

def process_all_lists(driver, list_names):
    """
    Process all lists: search -> select -> apply filters -> extract data -> save CSV.
    """
    print(f"\n📋 Starting to process {len(list_names)} lists...")

    successfully_processed = []
    failed_lists = []

    # Step 1: Go to profile section before starting
    if not navigate_to_profile_section(driver):
        print("❌ Failed to navigate to profile section. Cannot proceed.")
        return [], list_names


    import threading
    import sys

    def wait_for_enter_or_timeout(timeout_sec):
        """Wait for ENTER or timeout, returns True if ENTER, False if timeout."""
        result = {'entered': False}
        def wait_input():
            try:
                input()
                result['entered'] = True
            except Exception:
                pass
        t = threading.Thread(target=wait_input)
        t.daemon = True
        t.start()
        t.join(timeout=timeout_sec)
        return result['entered']

    for i, list_name in enumerate(list_names, 1):
        print(f"\n🔄 Processing list {i}/{len(list_names)}: '{list_name}'")
        try:
            # --- Step 2: Open Search UI ---
            if not open_search_ui(driver):
                print("❌ Could not open search UI")
                failed_lists.append(list_name)
                continue

            # --- Step 3: Search and Select List ---
            if not search_and_select_list(driver, list_name):
                print(f"❌ Could not find list '{list_name}'")
                failed_lists.append(list_name)
                continue


            # --- Step 4: Click the Contact button ---
            contact_button_xpaths = [
                '/html/body/div[2]/div/div[3]/div/div[2]/div/div[3]/div[1]/div/div[1]/div/button[2]',
                '//*[@id="scroll-container"]/div/div[2]/div/div[3]/div[1]/div/div[1]/div/button[2]'
            ]
            contact_clicked = False
            for xpath in contact_button_xpaths:
                try:
                    btn = driver.find_element(By.XPATH, xpath)
                    if btn.is_displayed() and btn.is_enabled():
                        btn.click()
                        print(f"✅ Clicked Contact button using xpath: {xpath}")
                        contact_clicked = True
                        break
                except Exception as e:
                    print(f"⚠️ Could not click Contact button with {xpath}: {e}")
            if not contact_clicked:
                print("❌ Could not find or click Contact button. Extraction may fail.")

            # --- Step 5: Prompt for manual filter ---
            print("\n🛑 Please manually set the filter for this list in the browser.")
            print("When done, press ENTER here. If you do not press ENTER within 2 minutes, extraction will start automatically.")
            entered = wait_for_enter_or_timeout(120)
            if entered:
                print("Proceeding with extraction...")
            else:
                print("2 minutes passed. Proceeding with extraction...")

            # --- Step 6: Extract Data ---
            # TODO: Replace 'list_xpath' with actual xpath for each list in future
            list_xpath = ''  # Placeholder, to be provided later
            try:
                data = extract_list_data(driver, list_name)
            except Exception as e:
                print(f"❌ Error during data extraction: {e}")
                failed_lists.append(list_name)
                continue
            if not data:
                print(f" data extracted for '{list_name}'")
                failed_lists.append(list_name)
                continue

            reset_ui_state(driver)
            time.sleep(2)  # small delay before next list

        except Exception as e:
            print(f"❌ Error processing '{list_name}': {e}")
            failed_lists.append(list_name)
            reset_ui_state(driver)



    return successfully_processed, failed_lists


def extract_list_data(driver, list_name):
    """
    Extract up to MEMBERS_PER_LIST rows from the currently visible table.
    After reaching the limit, stop and move to the next list.
    """

    print(f"📊 Extracting data for {list_name}...")

    # Get headers (extract visible text from nested divs)
    headers = driver.find_elements(By.XPATH, '//table/thead//th')
    header_names = []
    for h in headers:
        # Try to get the deepest visible text
        text = h.text.strip()
        if not text:
            # Try nested divs
            divs = h.find_elements(By.XPATH, './/div')
            for d in divs:
                t = d.text.strip()
                if t:
                    text = t
                    break
        header_names.append(text)

    # Remove empty headers (e.g., for checkbox column)
    header_names = [h for h in header_names if h]
    if not header_names:
        print("⚠️ No headers found!")
        return

    data = []
    extracted_count = 0
    last_row = None

    # Define the columns to extract (case-insensitive match)
    
    wanted_columns = ["Contact", "Title", "Contact info", "Company"]
    header_map = {}
    for idx, h in enumerate(header_names):
        for want in wanted_columns:
            if h.strip().lower() == want.lower():
                header_map[want] = idx
    if len(header_map) < len(wanted_columns):
        print(f"⚠️ Not all required columns found in table header! Found: {list(header_map.keys())}")
        return

    def clean_contact(cell_text):
        # Return first line or first comma-separated value that looks like a name
        lines = [l.strip() for l in cell_text.split('\n') if l.strip()]
        for l in lines:
            # Skip initials (e.g. 'EF') and duplicates
            if len(l) > 3 and not re.match(r'^[A-ZÅÄÖ]{1,3}$', l):
                return l
        # fallback: first non-empty
        return lines[0] if lines else ''

    def clean_title(cell_text):
        # Return first line or comma-separated value that looks like a title (not tenure)
        lines = [l.strip() for l in cell_text.split('\n') if l.strip()]
        for l in lines:
            if not re.search(r'(year|yr|månad|mos|month|in company)', l, re.I):
                return l
        return lines[0] if lines else ''

    def clean_contact_info(cell, driver=None):
        import time
        import re
        
        # Improved phone regex to match the specific formats you mentioned
        # Matches: +46705-274615, 076-8810100, +46722-361244, etc.
        phone_regex = r'(?:\+\d{1,3})?[0-9-]{8,15}'
        email_regex = r'[\w\.-]+@[\w\.-]+'
        
        cell_text = cell.text.strip()
        phones = []
        emails = []
        
        # Initial extraction from cell text
        initial_phones = re.findall(phone_regex, cell_text)
        initial_emails = re.findall(email_regex, cell_text)
        
        # Clean and validate initial phones
        for phone in initial_phones:
            clean_phone = re.sub(r'\D', '', phone)  # Remove all non-digits
            if len(clean_phone) >= 8:  # Valid phone should have at least 8 digits
                phones.append(phone)
        
        emails.extend(initial_emails)
        
        linkedin_url = ''
        
        try:
            # Find LinkedIn <a> directly and extract href (do not click)
            a_tags = cell.find_elements(By.XPATH, ".//a[contains(@href, 'linkedin.com')]")
            if a_tags:
                linkedin_url = a_tags[0].get_attribute('href')
            
            # Click all buttons except those inside <a> with linkedin.com
            buttons = cell.find_elements(By.XPATH, './/button')
            for btn in buttons:
                parent_a = btn.find_elements(By.XPATH, './ancestor::a[contains(@href, "linkedin.com")]')
                if parent_a:
                    continue
                
                aria = btn.get_attribute('aria-label')
                svg = btn.find_elements(By.XPATH, ".//*[name()='svg']")
                is_linkedin = False
                
                if aria and 'linkedin' in aria.lower():
                    is_linkedin = True
                
                for s in svg:
                    if 'linkedin' in s.get_attribute('outerHTML').lower():
                        is_linkedin = True
                
                if is_linkedin:
                    continue
                
                try:
                    btn.click()
                    time.sleep(1.5)  # Increased wait time for popup/overlay
                    
                    # After each button click, immediately check for the specific MUI tooltip structure
                    try:
                        # Look for the specific phone tooltip structure that appears
                        phone_tooltips = driver.find_elements(By.XPATH, "//*[starts-with(@id, 'contact-phone-')]//li[contains(@class, 'MuiMenuItem-root')]//div[contains(@class, 'MuiBox-root')]")
                        for tooltip in phone_tooltips:
                            tooltip_text = tooltip.text.strip()
                            if tooltip_text:
                                found_phones = re.findall(phone_regex, tooltip_text)
                                for p in found_phones:
                                    clean_p = re.sub(r'\D', '', p)
                                    if len(clean_p) >= 8:
                                        already_exists = False
                                        for existing_phone in phones:
                                            existing_clean = re.sub(r'\D', '', existing_phone)
                                            if existing_clean == clean_p:
                                                already_exists = True
                                                break
                                        if not already_exists:
                                            phones.append(p)
                                            print(f"Found phone after button click: {p}")  # Debug
                        
                        # Look for email tooltips too
                        email_tooltips = driver.find_elements(By.XPATH, "//*[starts-with(@id, 'contact-email-')]//li[contains(@class, 'MuiMenuItem-root')]//div[contains(@class, 'MuiBox-root')]")
                        for tooltip in email_tooltips:
                            tooltip_text = tooltip.text.strip()
                            if tooltip_text:
                                found_emails = re.findall(email_regex, tooltip_text)
                                for e in found_emails:
                                    if e not in emails:
                                        emails.append(e)
                                        print(f"Found email after button click: {e}")  # Debug
                                        
                    except Exception as e:
                        print(f"Error checking tooltips after button click: {e}")  # Debug
                except Exception:
                    continue
            
            # After clicking, try to extract phone/email from overlays/popups
            overlays = []
            try:
                # Look for various types of overlays and popups, prioritizing MUI tooltips
                overlay_selectors = [
                    "//*[starts-with(@id, 'contact-phone-')]",
                    "//*[starts-with(@id, 'contact-email-')]", 
                    "//*[@role='tooltip']",
                    "//*[contains(@class, 'MuiPopper-root')]",
                    "//*[contains(@class, 'MuiPopover')]",
                    "//*[contains(@class, 'MuiModal')]",
                    "//*[contains(@class, 'popup')]",
                    "//*[contains(@class, 'overlay')]",
                    "//*[contains(@class, 'tooltip')]",
                    "//*[@role='dialog']"
                ]
                
                for selector in overlay_selectors:
                    try:
                        found_overlays = driver.find_elements(By.XPATH, selector)
                        overlays.extend(found_overlays)
                    except Exception:
                        continue
                        
            except Exception:
                pass
            
            # Extract from overlays
            for overlay in overlays:
                try:
                    # First check if this is a MUI tooltip with specific structure
                    mui_items = []
                    try:
                        # Look for MUI MenuItem structure specifically
                        mui_items = overlay.find_elements(By.XPATH, ".//li[contains(@class, 'MuiMenuItem-root')]//div[contains(@class, 'MuiBox-root')]")
                    except Exception:
                        pass
                    
                    # Extract from MUI items first
                    for item in mui_items:
                        try:
                            item_text = item.text.strip()
                            if item_text:
                                # Look for phone numbers in the specific format
                                found_phones = re.findall(phone_regex, item_text)
                                for p in found_phones:
                                    clean_p = re.sub(r'\D', '', p)
                                    if len(clean_p) >= 8:
                                        already_exists = False
                                        for existing_phone in phones:
                                            existing_clean = re.sub(r'\D', '', existing_phone)
                                            if existing_clean == clean_p:
                                                already_exists = True
                                                break
                                        if not already_exists:
                                            phones.append(p)
                                            print(f"Found phone in MUI item: {p}")  # Debug
                                
                                # Look for emails
                                found_emails = re.findall(email_regex, item_text)
                                for e in found_emails:
                                    if e not in emails:
                                        emails.append(e)
                                        print(f"Found email in MUI item: {e}")  # Debug
                        except Exception:
                            continue
                    
                    # Also check the general overlay text
                    overlay_text = overlay.text.strip()
                    if overlay_text:
                        new_phones = re.findall(phone_regex, overlay_text)
                        new_emails = re.findall(email_regex, overlay_text)
                        
                        # Process new phones
                        for p in new_phones:
                            clean_p = re.sub(r'\D', '', p)
                            if len(clean_p) >= 8:
                                already_exists = False
                                for existing_phone in phones:
                                    existing_clean = re.sub(r'\D', '', existing_phone)
                                    if existing_clean == clean_p:
                                        already_exists = True
                                        break
                                if not already_exists:
                                    phones.append(p)
                                    print(f"Found phone in overlay text: {p}")  # Debug
                        
                        # Process new emails
                        for e in new_emails:
                            if e not in emails:
                                emails.append(e)
                                print(f"Found email in overlay text: {e}")  # Debug
                    
                    # Check for data-clipboard-text attribute
                    clipboard = overlay.get_attribute('data-clipboard-text')
                    if clipboard:
                        clipboard = clipboard.strip()
                        if re.match(phone_regex, clipboard):
                            clean_clipboard = re.sub(r'\D', '', clipboard)
                            if len(clean_clipboard) >= 8:
                                already_exists = False
                                for existing_phone in phones:
                                    existing_clean = re.sub(r'\D', '', existing_phone)
                                    if existing_clean == clean_clipboard:
                                        already_exists = True
                                        break
                                if not already_exists:
                                    phones.append(clipboard)
                                    print(f"Found phone in clipboard: {clipboard}")  # Debug
                        elif re.match(email_regex, clipboard) and clipboard not in emails:
                            emails.append(clipboard)
                            print(f"Found email in clipboard: {clipboard}")  # Debug
                            
                except Exception:
                    continue
            
            # Also check for phone/email in any element under the cell
            contact_selectors = [
                ".//*[starts-with(@id, 'contact-phone-')]//li",
                ".//*[starts-with(@id, 'contact-phone-')]//div",
                ".//*[starts-with(@id, 'contact-phone-')]//span",
                ".//*[starts-with(@id, 'contact-email-')]//li",
                ".//*[starts-with(@id, 'contact-email-')]//div",
                ".//*[starts-with(@id, 'contact-email-')]//span",
                ".//*[contains(@class, 'phone')]",
                ".//*[contains(@class, 'email')]"
            ]
            
            contact_elements = []
            for selector in contact_selectors:
                try:
                    elements = cell.find_elements(By.XPATH, selector)
                    contact_elements.extend(elements)
                except Exception:
                    continue
            
            for el in contact_elements:
                try:
                    element_text = el.text.strip()
                    if element_text:
                        new_phones = re.findall(phone_regex, element_text)
                        new_emails = re.findall(email_regex, element_text)
                        
                        # Process phones
                        for p in new_phones:
                            clean_p = re.sub(r'\D', '', p)
                            if len(clean_p) >= 8:
                                already_exists = False
                                for existing_phone in phones:
                                    existing_clean = re.sub(r'\D', '', existing_phone)
                                    if existing_clean == clean_p:
                                        already_exists = True
                                        break
                                if not already_exists:
                                    phones.append(p)
                        
                        # Process emails
                        for e in new_emails:
                            if e not in emails:
                                emails.append(e)
                    
                    # Check data-clipboard-text
                    clipboard = el.get_attribute('data-clipboard-text')
                    if clipboard:
                        clipboard = clipboard.strip()
                        if re.match(phone_regex, clipboard):
                            clean_clipboard = re.sub(r'\D', '', clipboard)
                            if len(clean_clipboard) >= 8:
                                already_exists = False
                                for existing_phone in phones:
                                    existing_clean = re.sub(r'\D', '', existing_phone)
                                    if existing_clean == clean_clipboard:
                                        already_exists = True
                                        break
                                if not already_exists:
                                    phones.append(clipboard)
                        elif re.match(email_regex, clipboard) and clipboard not in emails:
                            emails.append(clipboard)
                            
                except Exception:
                    continue
                    
            # Additional check: look for any newly appeared elements after button clicks
            time.sleep(0.5)  # Small additional wait
            try:
                # Search the entire page for phone numbers that might have appeared
                all_elements_with_text = driver.find_elements(By.XPATH, "//*[text()]")
                for elem in all_elements_with_text[-20:]:  # Check last 20 elements (recently added)
                    try:
                        elem_text = elem.text.strip()
                        if elem_text and len(elem_text) < 50:  # Likely contact info, not long text
                            found_phones = re.findall(phone_regex, elem_text)
                            for phone in found_phones:
                                clean_phone = re.sub(r'\D', '', phone)
                                if len(clean_phone) >= 8:
                                    already_exists = False
                                    for existing_phone in phones:
                                        existing_clean = re.sub(r'\D', '', existing_phone)
                                        if existing_clean == clean_phone:
                                            already_exists = True
                                            break
                                    if not already_exists:
                                        phones.append(phone)
                    except Exception:
                        continue
            except Exception:
                pass
                
        except Exception:
            pass
        
        # Format: phone, email, linkedin (comma separated, skip if missing)
        info_parts = []
        if phones:
            info_parts.append(phones[0])  # Take the first phone number found
        if emails:
            info_parts.append(emails[0])   # Take the first email found
        if linkedin_url:
            info_parts.append(linkedin_url)
        
        return ', '.join(info_parts)
     
    def clean_company(cell_text):
        # Extract full company name and website URL (even if in <a> tag)
        from selenium.webdriver.common.by import By
        import re
        # If cell_text is a WebElement, extract text and look for <a> tag
        if hasattr(cell_text, 'find_elements'):
            cell = cell_text
            # Get all text lines (excluding single-letter abbreviations)
            lines = [l.strip() for l in cell.text.split('\n') if l.strip() and len(l.strip()) > 1]
            name = lines[0] if lines else ''
            # Try to find a website URL in an <a> tag
            website = ''
            try:
                a_tags = cell.find_elements(By.XPATH, ".//a[contains(@href, '.')]")
                for a in a_tags:
                    href = a.get_attribute('href')
                    # Only take if it's not a LinkedIn or social link
                    if href and not re.search(r'linkedin|facebook|twitter|instagram', href, re.I):
                        website = href.replace('https://', '').replace('http://', '').strip('/')
                        break
            except Exception:
                pass
            # If no <a> tag, look for a URL in the text
            if not website:
                for l in lines:
                    m = re.search(r'(https?://)?([\w\.-]+\.[a-z]{2,})', l)
                    if m:
                        website = m.group(2)
                        break
            if name and website:
                return f"{name}, {website}"
            return name or website
        else:
            # Fallback: treat as plain text
            lines = [l.strip() for l in str(cell_text).split('\n') if l.strip() and len(l.strip()) > 1]
            name = lines[0] if lines else ''
            website = ''
            for l in lines:
                m = re.search(r'(https?://)?([\w\.-]+\.[a-z]{2,})', l)
                if m:
                    website = m.group(2)
                    break
            if name and website:
                return f"{name}, {website}"
            return name or website

    data = []
    extracted_count = 0
    last_row = None

    while extracted_count < MEMBERS_PER_LIST:
        rows = driver.find_elements(By.XPATH, '//table/tbody/tr')
        for row in rows:
            cells = row.find_elements(By.XPATH, ".//td")
            if not cells or len(cells) < 2:
                continue
            start_idx = 1 if cells[0].find_elements(By.XPATH, './/input[@type="checkbox"]') else 0
            row_dict = {}
            # Contact
            idx = header_map["Contact"] + start_idx
            contact = ''
            if idx < len(cells):
                cell = cells[idx]
                cell_text = cell.text.strip()
                contact = clean_contact(cell_text)
            row_dict["Contact"] = contact
            # Title
            idx = header_map["Title"] + start_idx
            title = ''
            if idx < len(cells):
                cell = cells[idx]
                cell_text = cell.text.strip()
                title = clean_title(cell_text)
            row_dict["Title"] = title
            # Contact info
            idx = header_map["Contact info"] + start_idx
            contact_info = ''
            if idx < len(cells):
                cell = cells[idx]
                contact_info = clean_contact_info(cell, driver)
            row_dict["Contact info"] = contact_info
            # Company
            idx = header_map["Company"] + start_idx
            company = ''
            if idx < len(cells):
                cell = cells[idx]
                cell_text = cell.text.strip()
                company = clean_company(cell_text)
            row_dict["Company"] = company
            # Always add the row, even if some fields are empty
            row_tuple = tuple(row_dict.get(col, '') for col in wanted_columns)
            if last_row is None or row_tuple != last_row:
                data.append(row_dict)
                last_row = row_tuple
                extracted_count += 1
                if extracted_count >= MEMBERS_PER_LIST:
                    break

        if extracted_count >= MEMBERS_PER_LIST:
            break

        # Move to next page if limit not reached
        try:
            # Find all pagination buttons
            pag_buttons = driver.find_elements(By.XPATH, "//nav//ul/li/button")
            next_button = None
            for btn in pag_buttons:
                # Look for button with aria-label 'Next page' or text '>'
                aria = btn.get_attribute('aria-label')
                text = btn.text.strip()
                if (aria and 'next' in aria.lower()) or text == '>' or text == '›':
                    next_button = btn
                    break
            if next_button and next_button.is_enabled():
                next_button.click()
                time.sleep(2)
            else:
                print("⚠️ No more pages or next button disabled.")
                break
        except Exception:
            print("⚠️ Next button not found or error during pagination.")
            break

    # Save CSV
    filename = f"{list_name}.csv".replace(" ", "_")
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=wanted_columns)
        writer.writeheader()
        writer.writerows(data)

    print(f"💾 Saved {len(data)} rows from {list_name} into {filename}")

def apply_filters(driver, industries, timeout=10):
    """
    Apply industry filters to the current list.
    industries: list of industry names from config (e.g. ['B2B', 'Cloud'])
    """
    wait = WebDriverWait(driver, timeout)

    try:
        # --- Step 1: Click the Industry dropdown ---
        industry_dropdown = wait.until(EC.element_to_be_clickable((
            By.XPATH, "//div[@id='scroll-container']/div/div[2]/div/div[2]/div/form/div/div/div/div/span/div"
        )))
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", industry_dropdown)
        industry_dropdown.click()
        print("✅ Opened industry dropdown")

        # --- Step 2: Click 2nd index (id='«r1fq»-option-1') ---
        option2 = wait.until(EC.element_to_be_clickable((By.ID, "«r1fq»-option-1")))
        option2.click()
        print("✅ Selected index 2 in industry dropdown")

        # --- Step 3: Click second dropdown ---
        sub_dropdown = wait.until(EC.element_to_be_clickable((By.ID, "customized-hook-demo-option-0")))
        sub_dropdown.click()
        print("✅ Opened sub-dropdown for industries")

        # --- Step 4: Loop through industries from config ---
        for industry in industries:
            try:
                search_box = wait.until(EC.element_to_be_clickable((
                    By.XPATH, "//input[@type='text' and contains(@class,'MuiInputBase-input')]"
                )))
                search_box.clear()
                search_box.send_keys(industry)
                time.sleep(1)

                # pick first suggestion
                suggestion = driver.find_elements(By.XPATH, "//li[contains(@id,'option-0')]")
                if suggestion:
                    suggestion[0].click()
                    print(f"✅ Industry '{industry}' applied")
                else:
                    print(f"⚠️ Industry '{industry}' not found, skipping")
            except Exception as e:
                print(f"⚠️ Error selecting industry '{industry}': {e}")
                continue

        # --- Step 5: Click Apply Filter button ---
        apply_btn = wait.until(EC.element_to_be_clickable((
            By.XPATH, "(.//*[normalize-space(text()) and normalize-space(.)='Undo changes'])[1]/following::span[1]"
        )))
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", apply_btn)
        apply_btn.click()
        print("✅ Applied all industry filters")

        return True

    except Exception as e:
        print(f"❌ Failed to apply industry filters: {e}")
        return False


def wait_for_command(driver):
    """Keep browser open with enhanced commands."""
    try:
        print("\nBrowser is running. Available commands:")
        print("  'lists' - Process all lists from config")
        print("  'close' - Exit")
        
        while True:
            command = input("\n>> ").strip().lower()
            
            if command == "close":
                break
            elif command == "lists":
                # Import list_names from config
                from config import list_names
                process_all_lists(driver, list_names)
            else:
                print("Unknown command. Available commands: 'lists', 'close'")
                
    except KeyboardInterrupt:
        print("\n🛑 Interrupted by user")
    finally:
        driver.quit()
        print("Browser closed.")