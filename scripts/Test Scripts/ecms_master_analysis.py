from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from bs4 import BeautifulSoup
import pandas as pd
import time
from datetime import datetime, timedelta
import re

# ===== CONFIGURATION =====
CHROMEDRIVER_PATH = r"C:\Users\matthew.lemmo\Downloads\chromedriver-win64\chromedriver.exe"
ECMS_URL = "https://www.ecms.penndot.pa.gov/ECMS/"
USERNAME = "mbj_matthewlemmo"
PASSWORD = "08061Clyde2016!"
FILTER_DISTRICT = "06"  # Leave empty for all
KNOWLEDGE_BASE_FILE = r"C:\Users\matthew.lemmo\Downloads\ECMS_Prefix_Knowledge_Base.csv"
OUTPUT_FILE = r"C:\Users\matthew.lemmo\Downloads\ECMS_Master_Analysis.csv"
# =======================

TODAY = datetime.now()
THREE_YEARS_AGO = TODAY - timedelta(days=1095)

print("="*80)
print("ECMS MASTER ANALYSIS - ALL PREFIXES")
print("="*80)

options = webdriver.ChromeOptions()
service = Service(CHROMEDRIVER_PATH)
driver = webdriver.Chrome(service=service, options=options)

all_data = []

def handle_alert():
    try:
        alert = WebDriverWait(driver, 2).until(EC.alert_is_present())
        alert.accept()
        time.sleep(1)
        return True
    except:
        return False

try:
    print("\n1. Login...")
    driver.get(ECMS_URL)
    time.sleep(2)
    driver.find_element(By.NAME, "userid").send_keys(USERNAME)
    driver.find_element(By.NAME, "password").send_keys(PASSWORD)
    driver.find_element(By.NAME, "login").click()
    time.sleep(3)
    print("   ✓ Logged in")
    handle_alert()
    
    # Load prefix knowledge base
    print("\n2. Loading prefix knowledge base...")
    df_prefixes = pd.read_csv(KNOWLEDGE_BASE_FILE)
    prefixes_list = df_prefixes['Prefix'].tolist()
    prefix_descriptions = dict(zip(df_prefixes['Prefix'], df_prefixes['Description']))
    print(f"   ✓ Loaded {len(prefixes_list)} prefixes")
    
    print("\n3. Processing each prefix...")
    
    for idx, prefix in enumerate(prefixes_list):
        print(f"\n   [{idx+1}/{len(prefixes_list)}] Prefix {prefix}...")
        
        try:
            # Navigate to Master Items
            print("      Navigating to Master Items...")
            cp_tab = driver.find_element(By.LINK_TEXT, "Construction Projects")
            cp_tab.click()
            time.sleep(2)
            
            resources = driver.find_element(By.XPATH, "//a[contains(text(), 'Resources')]")
            ActionChains(driver).move_to_element(resources).perform()
            time.sleep(2)
            
            master_items = driver.find_element(By.LINK_TEXT, "Master Items")
            master_items.click()
            time.sleep(4)
            handle_alert()
            
            # Click Advanced Search
            advanced_link = driver.find_element(By.LINK_TEXT, "Advanced Search")
            advanced_link.click()
            time.sleep(3)
            
            # Click magnifying glass to open prefix lookup
            lookup_btn = driver.find_element(By.XPATH, "//img[@alt='Find Item Prefix']")
            lookup_btn.click()
            time.sleep(4)
            
            # Find and click the "Add" button for this prefix
            print(f"      Finding Add button for {prefix}...")
            soup = BeautifulSoup(driver.page_source, 'html.parser')
            
            # Look for the row with this prefix and click its Add button
            found = False
            for table in soup.find_all('table'):
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all('td')
                    if len(cells) >= 2:
                        cell_prefix = cells[1].text.strip()
                        if cell_prefix == prefix:
                            # Found the row - click the Add button (image with select.gif)
                            try:
                                add_link = row.find('a', href=re.compile('addReturn'))
                                if add_link:
                                    add_link.click()
                                    time.sleep(4)
                                    found = True
                                    break
                            except:
                                pass
                if found:
                    break
            
            if not found:
                print(f"      WARNING: Could not find Add button for {prefix}")
                continue
            
            # Now we should be on the Master Item Search page with prefix pre-filled
            # Click Execute to see all items
            print(f"      Executing search for {prefix}...")
            execute_btn = driver.find_element(By.XPATH, "//button[text()='Execute']")
            execute_btn.click()
            time.sleep(4)
            
            # Extract all items for this prefix
            page = 1
            items_for_prefix = 0
            
            while True:
                soup = BeautifulSoup(driver.page_source, 'html.parser')
                table = soup.find('table', {'class': 'body'})
                
                if table:
                    rows = table.find_all('tr')[1:]
                    if not rows:
                        break
                    
                    for row in rows:
                        cells = row.find_all('td')
                        if len(cells) >= 3:
                            item_code = cells[1].text.strip()
                            description = cells[2].text.strip()
                            
                            if item_code and len(item_code) > 4:  # Looks like a full item code
                                all_data.append({
                                    'Prefix': prefix,
                                    'Prefix_Description': prefix_descriptions.get(prefix, ''),
                                    'Item_Code': item_code,
                                    'Item_Description': description,
                                    'Extracted_Timestamp': TODAY.strftime("%m/%d/%Y")
                                })
                                items_for_prefix += 1
                    
                    # Next page
                    try:
                        next_btn = driver.find_element(By.XPATH, "//a[contains(@href, 'action=next')]")
                        next_btn.click()
                        time.sleep(3)
                        page += 1
                    except:
                        break
                else:
                    break
            
            print(f"      ✓ Found {items_for_prefix} items")
        
        except Exception as e:
            print(f"      ERROR: {e}")
            continue
    
    # Save all data
    if all_data:
        df = pd.DataFrame(all_data)
        df.to_csv(OUTPUT_FILE, index=False)
        print(f"\n" + "="*80)
        print(f"✅ ANALYSIS COMPLETE")
        print(f"="*80)
        print(f"Total items extracted: {len(df)}")
        print(f"Total prefixes processed: {df['Prefix'].nunique()}")
        print(f"Saved to: {OUTPUT_FILE}")
        
        # Show sample
        print(f"\nSample data:")
        print(df.head(10).to_string())
    else:
        print("\n⚠️ No data extracted")

except Exception as e:
    print(f"\n❌ ERROR: {e}")
    import traceback
    traceback.print_exc()

finally:
    input("\nPress Enter to close...")
    driver.quit()